import os
import random
import tempfile
import traceback

from datetime import datetime
from datetime import timedelta
from datetime import timezone

import audio

import speakers


def fake():
    r=random.Random(0)

    return [r.uniform(-1,1) for i in range(192)]




def real(files,voice):

    with tempfile.TemporaryDirectory() as folder:

        source=f"{folder}/raw"


        with open(source,"wb") as f:
            files.download_to_stream(voice["audio"], f)


        target =f"{folder}/voice.wav"

        audio.run(audio.wav(source,target))
        out=speakers.call(["voice", target],300)



    if out["vector"] is None:
        return {"status":"failed"}


    change={"status": "ready", "vector": out["vector"],"model": "campplus-zh-en"}

    change["seconds"]=round(out["seconds"], 1)
    return change





def enroll(db, files):

    for voice in db.voiceprints.find({"status":"pending"}):

        change={"status":"ready","vector":fake(), "model":"fake","seconds":None}


        if os.getenv("STT","fake")!="fake":
            try:
                change=real(files,voice)
            except Exception:
                traceback.print_exc()
                change ={"status": "failed"}


        db.voiceprints.update_one({"_id": voice["_id"]}, {"$set":change})



def clean(db,files,days):


    old=datetime.now(timezone.utc)-timedelta(days=days)


    for meeting in db.meetings.find({"date": {"$lt":old}}):

        for file in files.find({"metadata.meeting":meeting["_id"]}):
            files.delete(file._id)


        gone={"audio.raw": None, "audio.play":None}

        db.meetings.update_one({"_id": meeting["_id"]},{"$set":gone})
