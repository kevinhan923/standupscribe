"""Exercise the real edit guard with overlapping Flask requests on local MongoDB."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from bson import ObjectId

from review import routes


def fail_meeting(db, meeting_id, step):
    state = {
        "status": "failed",
        "attempts": 3,
        "error": "Synthetic worker failure",
        "step": step,
    }
    db.meetings.update_one({"_id": meeting_id}, {"$set": state})


@pytest.mark.parametrize("resume_at", ["uploaded", "transcribed", "approved"])
def test_retry_is_a_single_state_transition(client, db, meeting, resume_at):
    key = {"_id": meeting["_id"]}
    url = f"/meetings/{meeting['_id']}/retry"
    fail_meeting(db, meeting["_id"], resume_at)
    response = client.post(url)
    assert response.status_code == 302
    current = db.meetings.find_one(key)
    assert current["status"] == resume_at
    assert current["error"] is None
    assert current["step"] is None
    assert current["attempts"] == 0

    # A repeated form submission cannot restart a job that already resumed.
    assert client.post(url).status_code == 400
    assert db.meetings.find_one(key) == current
    assert db.meeting_edits.find_one(key) is None


def test_edit_lease_is_scoped_to_one_meeting(app, client, db, meeting, owner, monkeypatch):
    original = meeting["_id"]
    second = ObjectId()
    db.meetings.insert_one({**meeting, "_id": second})
    for meeting_id in (original, second):
        fail_meeting(db, meeting_id, "uploaded")

    other_client = app.test_client()
    login = other_client.post("/account/login", data={
        "email": owner["email"],
        "password": "test-password",
    })
    assert login.status_code == 302
    entered = Event()
    release = Event()
    change = routes.change_meeting

    # Pause exactly before the write, after the real guard acquired its lease.
    def hold_first(record, values, extra=None):
        if record["_id"] == original and not entered.is_set():
            entered.set()
            if not release.wait(15):
                raise TimeoutError("Timed out waiting to resume the pending write")
        return change(record, values, extra)

    monkeypatch.setattr(routes, "change_meeting", hold_first)
    first_url = f"/meetings/{original}/retry"
    second_url = f"/meetings/{second}/retry"
    key = {"_id": original}
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(other_client.post, first_url)
        try:
            assert entered.wait(10)
            lease = db.meeting_edits.find_one(key)
            assert lease and lease["token"]
            assert client.post(first_url).status_code == 400
            assert db.meeting_edits.find_one(key)["token"] == lease["token"]
            assert client.post(second_url).status_code == 302
            assert db.meetings.find_one({"_id": second})["status"] == "uploaded"
            assert db.meetings.find_one(key)["status"] == "failed"
        finally:
            release.set()
        assert pending.result(timeout=10).status_code == 302

    assert db.meetings.find_one(key)["status"] == "uploaded"
    assert not db.meeting_edits.count_documents({"_id": {"$in": [original, second]}})


def test_lease_released_after_handler_exception(client, db, meeting, monkeypatch):
    def interrupt(*args, **kwargs):
        raise RuntimeError("Test interruption")

    fail_meeting(db, meeting["_id"], "uploaded")
    url = f"/meetings/{meeting['_id']}/retry"
    with monkeypatch.context() as context:
        context.setattr(routes, "change_meeting", interrupt)
        with pytest.raises(RuntimeError, match="Test interruption"):
            client.post(url)
    assert not db.meeting_edits.find_one({"_id": meeting["_id"]})
    assert client.post(url).status_code == 302
