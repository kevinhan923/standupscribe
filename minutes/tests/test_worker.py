import worker


def test_step_no_meeting(monkeypatch):

    monkeypatch.setattr(worker.jobs,"claim",lambda *args: None)

    assert worker.step(None) is False




def test_step_success(monkeypatch):
    meeting={"_id":"meeting-1"}
    calls=[]

    monkeypatch.setattr(worker.jobs,"claim",lambda db,start,busy: meeting if start=="transcribed" else None)
    monkeypatch.setattr(worker,"work",lambda db, item: calls.append(("work",item)))
    monkeypatch.setattr(worker.jobs,"finish",lambda *args: calls.append(("finish",args)))

    assert worker.step(None) is True

    assert calls[0]==("work",meeting)
    assert calls[1][0]=="finish"
    assert calls[1][1][1:]==("meeting-1", "summarizing","ready")





def test_step_failure(monkeypatch):
    meeting={"_id":"meeting-1"}

    calls =[]

    monkeypatch.setattr(worker.jobs,"claim",lambda db, start,busy: meeting if start == "transcribed" else None)


    def fail_work(db,item):
        raise RuntimeError("test error")

    monkeypatch.setattr(worker,"work",fail_work)

    monkeypatch.setattr(worker.jobs, "fail",lambda *args: calls.append(args))


    assert worker.step(None) is True
    assert calls[0][1:]==("meeting-1","summarizing","transcribed","report failed")



def test_work(db,monkeypatch):

    ada=db.members.insert_one({"name":"Ada"}).inserted_id
    ben=db.members.insert_one({"name":"Ben"}).inserted_id


    key=db.meetings.insert_one({"status":"transcribed","attempts":0,"attendees":[ben,ada]}).inserted_id

    db.sentences.insert_one({"meeting":key, "n":0,"speaker":ada,"text":"I finished the page."})


    def summarize(member,rows):
        good={"text":"Finished the page", "evidence":[0]}
        return {"did":[good,{"text":"Made up","evidence": [7]}],"doing":[],"blockers":[]}


    monkeypatch.setenv("LLM","groq")
    monkeypatch.setattr(worker.llm,"summarize",summarize)

    worker.step(db)

    first,second=db.reports.find_one({"meeting": key})["updates"]


    assert first["member"]==ben
    assert first["note"] =="no speech"

    assert [item["text"] for item in second["did"]]==["Finished the page"]
    assert db.meetings.find_one({"_id":key})["status"]=="ready"


def test_post(db,monkeypatch):

    monkeypatch.delenv("DISCORD",raising=False)

    key=db.meetings.insert_one({"status":"approved","attempts":0}).inserted_id

    assert worker.step(db) is True

    assert db.meetings.find_one({"_id":key})["status"]=="posted"
