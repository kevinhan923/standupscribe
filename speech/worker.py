import os
import tempfile
import time
import traceback

import gridfs

from dotenv import load_dotenv

from pymongo import MongoClient

import audio
import fakes
import jobs
import names
import sentences
import speakers
import stt
import voices
from errors import Stop




def write(db,meeting,made,clusters,rows):

    who={None:None}

    for c in clusters:
        who[c["n"]]=c["speaker"]


    rows.sort(key=lambda r: r["start"])


    for n,r in enumerate(rows):
        r["n"]=n
        r["meeting"]=meeting["_id"]

        r["speaker"]=who[r["cluster"]]
        r["edited"] =False

    db.sentences.delete_many({"meeting":meeting["_id"]})


    if rows:
        db.sentences.insert_many(rows)


    change={"clusters":clusters}

    change["audio.play"]=made["play"]
    change["audio.seconds"]=made["seconds"]
    db.meetings.update_one({"_id": meeting["_id"]},{"$set":change})




def mic(db,meeting,made, clusters,told):

    n=max([c["n"] for c in clusters], default=-1)+1


    turns,vectors=speakers.split(made["tracks"]["mic"]["wav"],1,made["seconds"])


    item={"n":n,"speaker": None, "score":None,"second":None,"flag": False}

    item["seconds"]=round(sum(t["end"]-t["start"] for t in turns), 1)


    if 0 in vectors:
        prints=names.prints(db,[meeting["owner"]])
        names.match([item],{n:vectors[0]}, prints,0)



    item["speaker"]=meeting["owner"]
    clusters.append(item)


    segments,words=stt.transcribe(made["tracks"]["mic"]["stt"],meeting["language"], told)

    whole=[{"start": 0, "end": made["seconds"],"n":n}]
    return sentences.build(segments,words,whole,"mic")





def real(db,meeting, made):

    people=list(meeting["attendees"])

    told=[m["name"] for m in db.members.find({"_id": {"$in":people}})]


    track="mix"

    if meeting["tracks"]==2:
        track ="sys"
        people.remove(meeting["owner"])


    paths=made["tracks"][track]
    count=len(people)+meeting["guests"]



    turns,vectors=speakers.split(paths["wav"], count,made["seconds"])
    clusters=speakers.clusters(turns)


    prints=names.prints(db,people)

    extra=meeting["guests"]+len(people) - len(prints)
    names.match(clusters,vectors,prints,extra)


    segments,words=stt.transcribe(paths["stt"],meeting["language"],told)

    rows=sentences.build(segments, words,turns,track)


    if track=="sys":
        rows=rows+mic(db,meeting,made,clusters,told)



    end="naming"

    if extra==0 and names.settled(clusters):
        end="transcribed"

    return clusters,rows,end



def work(db,files,meeting):

    with tempfile.TemporaryDirectory() as folder:

        made=audio.convert(files,meeting,folder)


        if os.getenv("STT", "fake")=="fake":
            clusters,rows=fakes.load(meeting["attendees"])
            
            end ="naming"
        else:
            clusters,rows,end=real(db,meeting,made)


    write(db,meeting,made,clusters,rows)
    return end


def step(db,files):
    meeting=jobs.claim(db,"uploaded","transcribing")


    if meeting is None:
        return False
    
    try:
        end=work(db,files,meeting)
    except Stop as stop:
        jobs.fail(db, meeting["_id"],"transcribing","uploaded",stop.error,stop.final)
        return True
    except Exception:
        traceback.print_exc()
        jobs.fail(db, meeting["_id"],"transcribing","uploaded","crashed")
        return True


    
    jobs.finish(db,meeting["_id"],"transcribing",end)

    return True




def main():

    load_dotenv()

    client=MongoClient(os.getenv("MONGO_URI","mongodb://localhost:27017"))

    db=client[os.getenv("MONGO_DB","standup")]

    files=gridfs.GridFSBucket(db, bucket_name="audio")

    jobs.recover(db, "transcribing","uploaded")

    last =time.time()
    day=0



    while True:
        if time.time()-last>300:
            jobs.recover(db,"transcribing","uploaded",45)
            last=time.time()


        if time.time()-day>86400:
            voices.clean(db,files, int(os.getenv("RETENTION","14")))
            day =time.time()


        voices.enroll(db,files)


        if not step(db,files):
            time.sleep(2)


if __name__ =="__main__":
    main()
