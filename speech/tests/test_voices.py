from datetime import datetime
from datetime import timedelta
from datetime import timezone

import gridfs

import voices


def test_enroll(db, monkeypatch):

    files=gridfs.GridFSBucket(db, bucket_name="audio")

    key=files.upload_from_stream("enroll",b"voice")


    db.voiceprints.insert_one({"member": "ada", "audio": key,"status":"pending"})

    out={"vector":[0.6,0.8],"seconds":30.0}



    monkeypatch.setenv("STT","groq")
    monkeypatch.setattr(voices.audio,"run",lambda command: None)
    monkeypatch.setattr(voices.speakers,"call", lambda args,limit:out)


    voices.enroll(db,files)

    voice=db.voiceprints.find_one({"member":"ada"})


    assert voice["status"]=="ready"
    assert voice["vector"] ==[0.6,0.8]




def test_clean(db):

    files=gridfs.GridFSBucket(db,bucket_name="audio")


    for days in [20,2]:

        tag={"meeting":days}

        raw=files.upload_from_stream("raw",b"raw", metadata=tag)
        play=files.upload_from_stream("play.m4a",b"play",metadata=tag)


        date=datetime.now(timezone.utc)-timedelta(days=days)
        audio={"raw":raw,"play":play}
        db.meetings.insert_one({"_id":days, "date":date,"audio":audio})



    voices.clean(db,files,14)


    assert db.meetings.find_one({"_id":20})["audio"]=={"raw":None, "play":None}

    assert len(list(files.find()))==2
