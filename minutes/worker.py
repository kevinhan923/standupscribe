import os
import time
import traceback

from dotenv import load_dotenv

from pymongo import MongoClient

import fakes

import jobs
import llm
import posts
import reports

from errors import Stop




def summarize_members(meeting, members,sentences):

    updates=[]

    for member in members:
        member_id=member["_id"]

        member_sentences=[sentence for sentence in sentences if sentence.get("speaker") == member_id]


        if not member_sentences:
            result={"did": [],"doing": [],"blockers": [],}
            note="no speech"
        else:
            try:
                result=llm.summarize(member,member_sentences)
                result=reports.validate_update(result,member_sentences)
                note=None
            except llm.LLMError as error:
                print(f"Summary failed for {member.get('name')}: {error}")
                result={"did":[],"doing": [],"blockers": [],}
                note=str(error)



        updates.append({"member": member_id,"note": note,"edited": False,"did": result.get("did",[]),"doing": result.get("doing",[]),"blockers": result.get("blockers", []),})


    return updates




def work(db,meeting):

    members=list(db.members.find({"_id": {"$in":meeting.get("attendees",[])}}))

    members.sort(key=lambda member: meeting["attendees"].index(member["_id"]))

    sentences=list(db.sentences.find({"meeting":meeting["_id"]}).sort("n",1))


    if os.getenv("LLM","fake")=="fake":
        report=fakes.build(meeting,members,sentences)
    else:
        report={"model": os.getenv("LLM_MODEL", "openai/gpt-oss-120b"),"updates": summarize_members(meeting,members,sentences),}


    old =db.reports.find_one({"meeting":meeting["_id"]})

    report["updates"]=reports.preserve_edits(old,report["updates"])
    report["meeting"]=meeting["_id"]

    db.reports.update_one({"meeting": meeting["_id"]},{"$set":report},upsert=True)





def post(db,meeting):

    try:
        posts.send(db,meeting)
    except Stop as stop:
        jobs.fail(db, meeting["_id"],"posting","approved",stop.error,stop.final)
        return
    except Exception:
        traceback.print_exc()
        jobs.fail(db,meeting["_id"],"posting","approved","discord failed")
        return


    jobs.finish(db,meeting["_id"], "posting","posted")


def step(db):
    meeting=jobs.claim(db,"approved","posting")

    if meeting is not None:
        post(db,meeting)
        return True


    meeting=jobs.claim(db, "transcribed","summarizing")

    if meeting is None:
        return False
    
    try:
        work(db,meeting)
    except Exception:
        traceback.print_exc()
        jobs.fail(db,meeting["_id"],"summarizing","transcribed","report failed")
        return True


    
    jobs.finish(db,meeting["_id"],"summarizing","ready")

    return True



def main():

    load_dotenv()

    client=MongoClient(os.getenv("MONGO_URI","mongodb://localhost:27017"))

    db=client[os.getenv("MONGO_DB","standup")]

    jobs.recover(db, "summarizing","transcribed")
    jobs.recover(db,"posting","approved")


    while True:
        if not step(db):
            time.sleep(2)


if __name__ =="__main__":
    main()
