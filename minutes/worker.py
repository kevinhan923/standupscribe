import os
import time
import traceback
from dotenv import load_dotenv
from pymongo import MongoClient
import fakes
import jobs




def work(db, meeting):
    members = list(db.members.find({
        "_id": {"$in": meeting.get("attendees", [])}
    }))
    sentences = list(
        db.sentences.find({"meeting": meeting["_id"]}).sort("n", 1)
    )
    report = fakes.build(meeting, members, sentences)
    report["meeting"] = meeting["_id"]

    db.reports.update_one(
        {"meeting": meeting["_id"]},
        {"$set": report},
        upsert=True,
    )






def step(db):
    meeting = jobs.claim(db, "transcribed", "summarizing")

    if meeting is None:
        return False
    try:
        work(db, meeting)
    except Exception as error:
        traceback.print_exc()
        jobs.fail(
            db,
            meeting["_id"],
            "summarizing",
            "transcribed",
            str(error),
        )
        return True

    jobs.finish(
        db,
        meeting["_id"],
        "summarizing",
        "ready",
    )
    return True





def main():
    load_dotenv()
    client = MongoClient(
        os.getenv("MONGO_URI", "mongodb://localhost:27017")
    )
    db = client[os.getenv("MONGO_DB", "standup")]
    jobs.recover(db, "summarizing", "transcribed")
    while True:
        if not step(db):
            time.sleep(2)




if __name__ == "__main__":
    main()