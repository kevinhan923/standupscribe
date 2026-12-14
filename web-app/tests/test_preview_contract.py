"""Discord preview boundaries, with no calls to Discord or a speech service."""

from datetime import datetime, timezone

import pytest
from bson import ObjectId

from review.routes import discord_preview


def preview(app, meeting, names, updates):
    with app.test_request_context():
        return discord_preview(meeting, {"updates": updates}, names)


def section(member, text):
    return {"member": member, "did": [{"text": text, "evidence": []}], "doing": [], "blockers": []}


@pytest.mark.parametrize(("instant", "local_date"), [
    (datetime(2027, 1, 1, 4, 59, 59), "31 December 2026"),
    (datetime(2027, 1, 1, 5), "1 January 2027"),
    (datetime(2026, 7, 1, 3, 59, 59, tzinfo=timezone.utc), "30 June 2026"),
    (datetime(2026, 7, 1, 4, tzinfo=timezone.utc), "1 July 2026"),
])
def test_new_york_midnight_with_empty_report(app, instant, local_date):
    meeting = {"_id": ObjectId(), "date": instant, "attendees": []}
    result = preview(app, meeting, {}, [])
    assert result["title"] == f"Standup Report - {local_date}"
    assert result["cards"] == []
    assert result["allowed_mentions"] == {"users": []}


def test_missing_member_and_guests_never_add_mentions_or_reviewer_credit(app, db, meeting):
    ada, ben = meeting["attendees"]
    names = {m["_id"]: m for m in db.members.find()}
    missing = ObjectId()
    meeting.update(attendees=[missing, ada], guests=2, approver=missing)
    result = preview(app, meeting, names, [section(missing, "Still visible"), section(ada, "Done")])
    assert result["mentions"] == names[ada]["name"]
    assert names[ben]["discord"] not in result["content"]
    assert result["allowed_mentions"]["users"] == []
    assert [card["title"] for card in result["cards"]] == ["Unknown member", names[ada]["name"]]
    assert "Still visible" in result["text"]
    assert all("footer" not in card for card in result["cards"])


@pytest.mark.parametrize(("count", "budget"), [(5, 1000), (6, 833), (7, 714)])
def test_card_budget_boundary_and_link_placement(app, count, budget):
    app.config["SITE"] = "https://standup.example.test/team/"
    members = [ObjectId() for _ in range(count)]
    names = {member: {"name": f"Member {i}"} for i, member in enumerate(members)}
    meeting = {
        "_id": ObjectId(), "date": datetime(2026, 3, 1, 12), "attendees": members,
        "approver": members[1],
    }
    prefix = "did\n• "
    suffix = "\ndoing\n• none\nblockers\n• none"
    exact = "界" * (budget - len(prefix + suffix))
    updates = [section(member, exact if i == 0 else exact + "!") for i, member in enumerate(members)]
    result = preview(app, meeting, names, updates)
    cards = result["cards"]
    link = f"https://standup.example.test/team/meetings/{meeting['_id']}"
    assert len(cards) == count
    assert [card.get("url") for card in cards] == [link] + [None] * (count - 1)
    assert cards[0]["description"] == prefix + exact + suffix
    for card in cards[1:]:
        assert len(card["description"]) <= budget
        assert card["description"].endswith("\n" + link)
    assert [card.get("footer") for card in cards] == [None] * (count - 1) + ["Reviewed by Member 1"]
    assert result["text"].endswith("\nReviewed by Member 1")
