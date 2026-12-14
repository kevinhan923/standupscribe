"""Supplementary acceptance checks for this stage of the local review."""

from io import BytesIO
from urllib.parse import urlsplit


def detail(meeting):
    return f"/meetings/{meeting['_id']}"


def page(client, meeting):
    response = client.get(detail(meeting))
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_anonymous_upload_is_redirected_before_any_write(anon, db, meeting):
    key = {"_id": meeting["_id"]}
    db.meetings.update_one(key, {"$set": {"status": "new"}})
    url = detail(meeting) + "/upload"
    for response in (anon.get(detail(meeting)), anon.post(url, data={
        "audio": (BytesIO(b"test bytes"), "sample.m4a"),
    })):
        assert response.status_code == 302
        assert urlsplit(response.location).path == "/account/login"
    assert db.meetings.find_one(key)["status"] == "new"
    assert db["audio.files"].count_documents({"metadata.meeting": meeting["_id"]}) == 0
    assert db.meeting_edits.find_one(key) is None


def test_upload_form_and_processing_state(client, db, meeting):
    key = {"_id": meeting["_id"]}
    db.meetings.update_one(key, {"$set": {"status": "new"}})
    url = detail(meeting) + "/upload"
    assert f'href="{url}"' in page(client, meeting)
    form = client.get(url).get_data(as_text=True)
    assert 'enctype="multipart/form-data"' in form and 'name="audio"' in form
    response = client.post(url, data={
        "tracks": "2", "audio": (BytesIO(b"test bytes"), "sample.m4a"),
    })
    assert response.location == detail(meeting)
    stored = db.meetings.find_one(key)
    assert (stored["status"], stored["tracks"]) == ("uploaded", 2)
    audio = db["audio.files"].find_one({"_id": stored["audio"]["raw"]})
    assert audio["metadata"] == {"kind": "raw", "meeting": meeting["_id"]}
    busy = page(client, meeting)
    assert 'http-equiv="refresh" content="5"' in busy
    assert f'href="{url}"' not in busy and "Delete meeting" not in busy
