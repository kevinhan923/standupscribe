import pytest

import names


def cluster(n):
    return {"n":n,"speaker":None, "score":None,"second":None,"flag":False}




def test_prints(db):


    for vector in [[2.0,0.0], [4.0,8.0]]:
        voice={"member": "ada", "status": "ready","vector":vector}

        db.voiceprints.insert_one(voice)


    prints=names.prints(db,["ada", "ben"])

    assert list(prints)==["ada"]
    assert prints["ada"]==pytest.approx([0.6,0.8])





def test_match():

    clusters=[cluster(0),cluster(1)]

    vectors={0:[4.0,3.0], 1:[1.0,0.0]}
    prints ={"ada":[1.0,0.0],"ben": [0.0,1.0]}


    names.match(clusters,vectors,prints, 1)


    assert [c["speaker"] for c in clusters]==[None,"ada"]

    assert [c["score"] for c in clusters]==[0.8, 1.0]
    assert [c["flag"] for c in clusters] ==[True,False]



def test_settled():
    clusters=[cluster(0)]

    assert names.settled(clusters) is False


    clusters[0]["speaker"]="ada"

    assert names.settled(clusters) is True
