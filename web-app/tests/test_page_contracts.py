"""Exercise the rendered pages against the team's Flask and database fixtures."""

from datetime import timedelta
from html.parser import HTMLParser
from xml.etree.ElementTree import TreeBuilder

import pytest


class Page(HTMLParser):
    """Expose the application's HTML as a searchable tree, including boolean attributes."""

    void = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self):
        super().__init__()
        self.tree = TreeBuilder()

    def handle_starttag(self, tag, attrs):
        self.tree.start(tag, {name: value or "" for name, value in attrs})
        if tag in self.void:
            self.tree.end(tag)

    def handle_endtag(self, tag):
        if tag not in self.void:
            self.tree.end(tag)

    def handle_data(self, data):
        self.tree.data(data)


def read_page(client, path):
    response = client.get(path)
    assert response.status_code == 200, path
    parser = Page()
    parser.feed(response.get_data(as_text=True))
    parser.close()
    return parser.tree.close()


def one(root, path):
    matches = root.findall(path)
    assert len(matches) == 1, f"Expected one {path}, got {len(matches)}"
    return matches[0]


def post_form(page):
    form = one(page, "./body/main/form")
    assert form.get("method", "").lower() == "post"
    token = one(form, ".//input[@name='csrf_token']")
    assert token.get("type") == "hidden" and token.get("value")
    assert token.get("value") == one(page, "./head/meta[@name='csrf']").get("content")
    one(form, ".//button[@type='submit']")
    return form


@pytest.mark.parametrize("mode,other", [("login", "register"), ("register", "login")])
def test_account_fields_match_the_form_mode(anon, mode, other):
    page = read_page(anon, f"/account/{mode}")
    form = post_form(page)
    one(page, f".//main/a[@href='/account/{other}']")
    inputs = form.findall(".//input[@name]")
    fields = {field.get("name"): field for field in inputs}
    expected = {"email", "password", "csrf_token"}
    if mode == "register":
        expected.update({"name", "invite"})
        assert fields["name"].get("autocomplete") == "name"
    assert set(fields) == expected and len(inputs) == len(fields)
    for name in expected - {"csrf_token"}:
        assert "required" in fields[name].attrib and "disabled" not in fields[name].attrib
    assert fields["email"].get("type") == fields["email"].get("autocomplete") == "email"
    assert fields["password"].get("type") == "password"
    hint = "new-password" if mode == "register" else "current-password"
    assert fields["password"].get("autocomplete") == hint


def test_notice_copy_targets_one_readonly_field_without_submitting(client):
    page = read_page(client, "/meetings/new")
    form = post_form(page)
    copy = one(form, ".//button[@data-copy]")
    assert copy.get("type") == "button" and copy.get("data-copy") == "notice"
    field = one(page, ".//*[@id='notice']")
    assert field.tag == "textarea" and "readonly" in field.attrib
    assert "recorded" in field.text and "consent" in field.text
    one(form, ".//label[@for='notice']")
    checkbox = one(form, ".//input[@name='consent']")
    assert checkbox.get("type") == "checkbox" and "required" in checkbox.attrib
    assert "checked" not in checkbox.attrib
    script = one(page, ".//script[@src='/static/review.js']")
    assert "defer" in script.attrib
    with client.get(script.get("src")) as response:
        assert response.status_code == 200 and b"[data-copy]" in response.data


def test_attendee_choices_follow_recording_consent(client, db, meeting):
    owner, guest = map(str, meeting["attendees"])
    form = post_form(read_page(client, "/meetings/new"))
    attendees = form.findall(".//input[@name='attendees']")
    assert {item.get("value") for item in attendees} == {owner, guest}
    for item in attendees:
        assert item.get("type") == "checkbox"
        assert ("checked" in item.attrib) == (item.get("value") == owner)
        assert ("disabled" in item.attrib) == (item.get("value") == owner)
    db.members.update_one({"_id": meeting["attendees"][1]}, {"$set": {"recording": None}})
    form = post_form(read_page(client, "/meetings/new"))
    assert one(form, ".//input[@name='attendees']").get("value") == owner


def test_recording_and_voice_consent_round_trip_independently(client):
    for chosen in ({"voice"}, {"recording"}, {"voice", "recording"}, set()):
        response = client.post("/consent", data={name: "on" for name in chosen})
        assert response.location == "/meetings"
        form = post_form(read_page(client, "/consent"))
        boxes = form.findall(".//input[@type='checkbox']")
        assert {box.get("name") for box in boxes} == {"recording", "voice"}
        assert all("required" not in box.attrib and "disabled" not in box.attrib for box in boxes)
        assert {box.get("name") for box in boxes if "checked" in box.attrib} == chosen
        enrollment = read_page(client, "/voice")
        upload = enrollment.find(".//main//input[@type='file']")
        assert (upload is not None) == ("voice" in chosen)


def test_upload_file_picker_and_return_link_belong_to_this_meeting(client, db, meeting):
    path = f"/meetings/{meeting['_id']}"
    db.meetings.update_one({"_id": meeting["_id"]}, {"$set": {"status": "new"}})
    page = read_page(client, path + "/upload")
    form = post_form(page)
    assert form.get("action") in (None, "", path + "/upload")
    picker = one(form, ".//input[@type='file']")
    assert "required" in picker.attrib and "multiple" not in picker.attrib
    assert {part.strip() for part in picker.get("accept", "").split(",")} == {"audio/*", ".webm", ".mp4"}
    one(page, f".//main/a[@href='{path}']")
    info = one(page, ".//main/p").text
    assert meeting["title"] in info and "200 MB" in info


def test_meeting_list_preserves_title_date_status_and_order(client, db, meeting):
    earlier = {**meeting, "date": meeting["date"] - timedelta(days=1),
               "title": "Design <review> & QA", "status": "failed"}
    del earlier["_id"]
    earlier["_id"] = db.meetings.insert_one(earlier).inserted_id
    page = read_page(client, "/meetings")
    items = page.findall(".//main/ul/li")
    assert len(items) == 2
    for item, expected in zip(items, [meeting, earlier]):
        link = one(item, "./a")
        assert link.get("href") == f"/meetings/{expected['_id']}"
        assert link.text == expected["title"]
        label = one(item, "./span").text
        assert expected["date"].date().isoformat() in label and expected["status"] in label


def test_detail_status_delete_action_and_discord_warning(client, db, meeting):
    path = f"/meetings/{meeting['_id']}"
    processing = {"transcribing", "transcribed", "summarizing", "approved", "posting"}
    for state in ("new", "transcribing", "naming", "transcribed", "summarizing", "ready",
                  "approved", "posting", "posted", "failed"):
        change = {"status": state, "discord": "1234" if state == "posted" else None}
        db.meetings.update_one({"_id": meeting["_id"]}, {"$set": change})
        page = read_page(client, path)
        assert one(page, ".//main/h1").text == meeting["title"]
        assert f"Status: {state}" in [p.text for p in page.findall(".//main/p[@role='status']")]
        refresh = page.find("./head/meta[@http-equiv='refresh']")
        delete = page.find(f".//main/form[@action='{path}/delete']")
        assert (refresh is not None) == (state in processing), state
        assert (delete is None) == (state in processing), state
        if delete is not None:
            assert delete.get("method") == "post"
            one(delete, "./input[@name='csrf_token']")
            warning = "Delete the published Discord message manually."
            assert (warning in "".join(delete.itertext())) == (state == "posted"), state
