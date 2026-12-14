"""Report form and MongoDB invariants for the stage 08 routes and later."""

import re

from bson import ObjectId


def test_two_members_can_save_from_the_same_page_without_overwriting_each_other(client, db, meeting):
    key = {"meeting": meeting["_id"]}
    ada, ben = meeting["attendees"]
    original = db.reports.find_one(key)["updates"][0]
    second = {
        "member": ben, "note": "Manual entry", "edited": False,
        "did": [], "doing": [], "blockers": [],
    }
    db.reports.update_one(key, {"$push": {"updates": second}})
    other = {"meeting": ObjectId(), "updates": [original, second]}
    db.reports.insert_one(other)

    path = f"/meetings/{meeting['_id']}"
    html = client.get(path).get_data(as_text=True)
    versions = dict(re.findall(
        r'name="member" value="([a-f0-9]+)">\s*<input [^>]*name="version" value="([a-f0-9]+)"',
        html,
    ))
    assert set(versions) == {str(ada), str(ben)}
    for member, changes in [(ben, {"new-blockers": "Review needed"}), (ada, {"did-0": "Shipped"})]:
        form = {"member": str(member), "version": versions[str(member)], **changes}
        assert client.post(path + "/report", data=form).location == path

    assert db.reports.find_one(key)["updates"] == [
        {**original, "did": [{"text": "Shipped", "evidence": [0]}], "edited": True},
        {**second, "blockers": [{"text": "Review needed", "evidence": []}], "edited": True},
    ]
    assert db.reports.find_one({"_id": other["_id"]}) == other


def test_evidence_follows_retained_items_after_compaction(client, db, meeting):
    key = {"meeting": meeting["_id"]}
    db.reports.update_one(key, {"$push": {"updates.0.did": {"text": "Second", "evidence": [0, 1]}}})
    path = f"/meetings/{meeting['_id']}"
    form = {
        "member": str(meeting["owner"]), "did-0": "   ", "did-1": "  Reviewed  ",
        "evidence-did-1": "0,1", "new-did": "  Added by hand  ", "new-blockers": "  ",
    }
    assert client.post(path + "/report", data=form).location == path
    section = db.reports.find_one(key)["updates"][0]
    assert section["did"] == [
        {"text": "Reviewed", "evidence": [0, 1]}, {"text": "Added by hand", "evidence": []},
    ]
    assert section["blockers"] == []
    html = client.get(path).get_data(as_text=True)
    assert 'name="evidence-did-0" value="0,1"' in html
    assert 'name="evidence-did-1" value=""' in html


def test_orphan_section_cannot_requeue_a_posted_meeting(client, db, meeting):
    key = {"meeting": meeting["_id"]}
    orphan = ObjectId()
    db.reports.update_one(key, {"$set": {"updates.0.member": orphan}})
    db.meetings.update_one({"_id": meeting["_id"]}, {"$set": {"status": "posted"}})
    before = db.reports.find_one(key)
    url = f"/meetings/{meeting['_id']}/report"
    for target in (orphan, meeting["owner"]):
        response = client.post(url, data={"member": str(target), "did-0": "Wrong section"})
        assert response.status_code == 400
    assert db.meetings.find_one({"_id": meeting["_id"]})["status"] == "posted"
    assert db.reports.find_one(key) == before


def test_requeued_post_retains_delivery_reference_and_rejects_further_edits(client, db, meeting):
    key = {"_id": meeting["_id"]}
    delivery = {"discord": "987654", "approver": meeting["attendees"][1]}
    db.meetings.update_one(key, {"$set": {"status": "posted", **delivery}})
    url = f"/meetings/{meeting['_id']}/report"
    form = {"member": str(meeting["owner"]), "did-0": "Corrected for delivery"}
    assert client.post(url, data=form).status_code == 302
    assert db.meetings.find_one({**key, "status": "approved", **delivery}) is not None
    assert client.post(url, data={**form, "did-0": "Late edit"}).status_code == 400
    saved = db.reports.find_one({"meeting": meeting["_id"]})
    assert saved["updates"][0]["did"][0]["text"] == form["did-0"]
