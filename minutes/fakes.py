def build(meeting, members, sentences):
    """Build a deterministic demo report from the meeting transcript."""

    member_map = {member["_id"]: member for member in members}
    updates = []



    for member_id in meeting.get("attendees", []):
        member = member_map.get(member_id)
        if member is None:
            continue

        rows = [
            sentence for sentence in sentences
            if sentence.get("speaker") == member_id
        ]

        did = []
        doing = []
        blockers = []




        for sentence in rows:
            text = sentence.get("text", "").strip()
            if not text:
                continue

            lower = text.lower()
            item = {
                "text": text,
                "evidence": [sentence["n"]],
            }

            if any(word in lower for word in (
                "blocked", "blocker", "can't", "cannot", "waiting for"
            )):
                blockers.append(item)
            elif any(word in lower for word in (
                "working on", "working", "adding", "will "
            )):
                doing.append(item)
            elif any(word in lower for word in (
                "finished", "completed", "merged", "done", "set up"
            )):
                did.append(item)



        updates.append({
            "member": member_id,
            "note": None,
            "edited": False,
            "did": did,
            "doing": doing,
            "blockers": blockers,
        })


    return {
            "model":"fake",
            "updates": updates,
    }