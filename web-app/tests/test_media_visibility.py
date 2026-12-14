"""Optional audio endpoints are registered only on each test application."""

from bson import ObjectId


def login(anon, owner):
    response = anon.post("/account/login", data={
        "email": owner["email"], "password": "test-password",
    })
    assert response.status_code == 302


def test_playback_requires_a_get_route(app, anon, owner, db, meeting):
    @app.post("/meetings/<meeting_id>/audio")
    def upload_only(meeting_id):
        raise AssertionError("Looking up a route must not send audio")

    login(anon, owner)
    db.meetings.update_one({"_id": meeting["_id"]}, {"$set": {"audio.play": ObjectId()}})
    page = anon.get(f"/meetings/{meeting['_id']}")
    assert page.status_code == 200
    assert b'id="meeting-audio"' not in page.data
    assert b"Play sentence" not in page.data
    assert b"Transcript" in page.data


def test_record_link_needs_owner_and_a_new_meeting(app, anon, db, owner, meeting):
    @app.get("/meetings/<meeting_id>/record")
    def recorder(meeting_id):
        raise AssertionError("Rendering a link must not start recording")

    login(anon, owner)
    path = f"/meetings/{meeting['_id']}"
    key = {"_id": meeting["_id"]}
    href = f'href="{path}/record"'
    assert href not in anon.get(path).get_data(as_text=True)
    db.meetings.update_one(key, {"$set": {"status": "new"}})
    assert href in anon.get(path).get_data(as_text=True)
    db.meetings.update_one(key, {"$set": {"owner": meeting["attendees"][1]}})
    other = anon.get(path).get_data(as_text=True)
    assert href not in other
    assert f'href="{path}/upload"' in other
