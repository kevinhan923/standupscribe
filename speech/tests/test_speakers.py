from types import SimpleNamespace

import speakers


def test_split(monkeypatch):

    seen=[]


    def run(command,stdout, timeout):
        seen.append(command[-3:])

        text=b'{"turns": [[0.5, 2.0, 1]], "vectors": {"1": [0.6, 0.8]}}'
        return SimpleNamespace(returncode=0,stdout=text)


    monkeypatch.setattr(speakers.subprocess, "run",run)

    turns,vectors=speakers.split("mix.wav",4, 120.0)


    assert seen==[["split","mix.wav","4"]]

    assert turns==[{"start":0.5, "end":2.0,"n":1}]
    assert vectors =={1:[0.6,0.8]}





def test_clusters():

    turns=[
        {"start":0.0,"end":2.0, "n":1},
        {"start": 3.0, "end": 4.5,"n":0},

        {"start":5.0,"end":6.0,"n": 1},
    ]


    out=speakers.clusters(turns)

    assert [c["n"] for c in out]==[0, 1]
    assert [c["seconds"] for c in out]==[1.5,3.0]


    assert out[0]["speaker"] is None
