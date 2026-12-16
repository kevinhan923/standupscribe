from bson import ObjectId
import fakes





def test_build_demo_report():
    ada = ObjectId()
    ben = ObjectId()
    meeting = {"attendees": [ada, ben]}

    members = [
        {"_id": ada, "name": "Ada"},
        {"_id": ben, "name": "Ben"},
    ]

    sentences = [
        {"n": 0, "speaker": ada, "text": "I finished the upload page."},
        {"n": 1, "speaker": ada, "text": "I am working on the meeting list."},
        {"n": 2, "speaker": ben, "text": "I am blocked by the invite code."},
    ]

    report = fakes.build(meeting, members, sentences)
    assert len(report["updates"]) == 2
    ada_report = report["updates"][0]
    ben_report = report["updates"][1]
    assert ada_report["did"][0]["evidence"] == [0]
    assert ada_report["doing"][0]["evidence"] == [1]
    assert ada_report["blockers"] == []
    assert ben_report["blockers"][0]["evidence"] == [2]
    assert report["model"] == "fake"