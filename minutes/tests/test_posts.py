from datetime import datetime
from types import SimpleNamespace

import posts


def make(db,discord):
    ada=db.members.insert_one({"name":"Ada Lin", "discord":"111"}).inserted_id

    meeting={"attendees":[ada],"approver": ada,"discord":discord}
    meeting["date"]=datetime(2026,12,9,19)

    db.meetings.insert_one(meeting)


    row={"member":ada,"did":[{"text":"Finished the page","evidence":[0]}],"doing":[],"blockers":[]}
    db.reports.insert_one({"meeting":meeting["_id"],"updates":[row]})

    return meeting




def fake(monkeypatch,codes):

    sent=[]


    def request(method,url,json,timeout):
        sent.append((method,url,json))
        code=codes[len(sent)-1]

        return SimpleNamespace(ok=code==200,status_code=code,json=lambda: {"id":"900"})


    monkeypatch.setenv("DISCORD","https://discord.com/api/webhooks/1/abc")
    monkeypatch.setattr(posts.requests, "request",request)
    return sent





def test_send(db, monkeypatch):

    sent=fake(monkeypatch,[200])
    meeting=make(db,None)

    posts.send(db,meeting)

    method,url,body=sent[0]


    assert method=="POST"
    assert url=="https://discord.com/api/v10/webhooks/1/abc?wait=true"

    assert "<@111>" in body["content"]
    assert body["embeds"][0]["footer"]["text"] =="Reviewed by Ada"


    assert db.meetings.find_one({"_id":meeting["_id"]})["discord"]=="900"




def test_gone(db,monkeypatch):

    sent=fake(monkeypatch, [404,200])
    meeting=make(db,"500")

    posts.send(db,meeting)

    assert [s[0] for s in sent]==["PATCH","POST"]

    assert sent[0][1].endswith("/messages/500")
    assert list(sent[0][2])==["embeds"]

    assert db.meetings.find_one({"_id": meeting["_id"]})["discord"]=="900"
