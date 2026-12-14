def test_transcript(client, meeting):
    path = f"/meetings/{meeting['_id']}"
    page = client.get(path)
    assert page.status_code == 200
    assert b"Sentence number 0" in page.data


def test_retry(client, db, meeting):
    path = f"/meetings/{meeting['_id']}"
    db.meetings.update_one({}, {"$set": {
        "status": "failed", "error": "discord failed", "step": "approved", "attempts": 3,
    }})
    assert b"discord failed" in client.get(path).data
    assert client.post(path + "/retry").status_code == 302
    updated = db.meetings.find_one({})
    assert (updated["status"], updated["attempts"], updated["error"], updated["step"]) == ("approved", 0, None, None)
