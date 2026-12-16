import worker


def test_step(db,monkeypatch):
    meeting={"status":"uploaded", "attempts":0,"locked":None}
    meeting["attendees"]=["ada","ben"]
    meeting["clusters"]=[]


    key=db.meetings.insert_one(meeting).inserted_id


    made={"play": "play", "seconds": 10.0}

    monkeypatch.setattr(worker.audio,"convert",lambda files,meeting,folder: made)

    assert worker.step(db,None) is True

    meeting=db.meetings.find_one({"_id":key})


    assert meeting["status"]=="naming"
    assert meeting["audio"]==made

    assert len(meeting["clusters"])==4
    assert db.sentences.count_documents({"meeting": key})==12




def test_real(db, monkeypatch):

    ada=db.members.insert_one({"name":"Ada"}).inserted_id

    db.voiceprints.insert_one({"member": ada, "status": "ready","vector":[1.0,0.0]})


    meeting={"status":"uploaded","attempts":0, "locked":None}
    meeting["attendees"]=[ada]
    meeting["guests"]=0

    meeting["language"]="en"
    meeting["tracks"] =1


    key=db.meetings.insert_one(meeting).inserted_id



    made={"play":"play","seconds":10.0, "tracks":{"mix":{"wav":"mix.wav","stt":"mix.flac"}}}

    turns=[{"start": 0.0, "end": 4.0,"n":0}]
    segments=[{"start":0.5,"end":3.5, "text":" No blockers."}]


    monkeypatch.setenv("STT","groq")

    monkeypatch.setattr(worker.audio,"convert", lambda files,meeting,folder:made)
    monkeypatch.setattr(worker.speakers,"split",lambda wav,count,seconds: (turns,{0:[1.0, 0.0]}))
    monkeypatch.setattr(worker.stt,"transcribe",lambda path,language,names:(segments,[]))


    worker.step(db,None)

    row =db.sentences.find_one({"meeting":key})


    assert row["text"]=="No blockers."
    assert row["speaker"]==ada

    assert db.meetings.find_one({"_id":key})["status"] =="transcribed"





def test_mic(db,monkeypatch):
    ada=db.members.insert_one({"name":"Ada"}).inserted_id

    ben=db.members.insert_one({"name": "Ben"}).inserted_id


    meeting={"status":"uploaded","attempts":0,"locked":None}




    meeting["owner"]=ada
    meeting["attendees"]=[ada, ben]
    meeting["guests"]=0
    meeting["language"]="en"
    meeting["tracks"]=2

    key=db.meetings.insert_one(meeting).inserted_id


    made ={"play":"play","seconds":10.0,"tracks":{}}

    for name in ["mix","mic", "sys"]:
        made["tracks"][name]={"wav":name+".wav", "stt":name+".flac"}



    turns={"sys.wav":[{"start":0.0,"end":4.0, "n":0}],"mic.wav":[{"start":5.0,"end":9.0,"n":0}]}

    segments=[{"start":0.5, "end":3.5,"text":" Any blockers?"},{"start":5.5,"end":8.5, "text":" No blockers."}]

    monkeypatch.setenv("STT", "groq")


    monkeypatch.setattr(worker.audio,"convert",lambda files,meeting,folder:made)

    monkeypatch.setattr(worker.speakers,"split",lambda wav,count,seconds:(turns[wav],{0:[1.0,0.0]}))
    monkeypatch.setattr(worker.stt,"transcribe",lambda path,language,names: (segments,[]))

    worker.step(db,None)


    assert db.sentences.count_documents({"meeting":key})==2
    assert db.sentences.find_one({"meeting":key, "n":0})["speaker"] is None
    assert db.sentences.find_one({"meeting":key,"n":1})["speaker"]==ada
