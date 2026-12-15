from types import SimpleNamespace

import stt



def test_keep():

    segments=[{"start":0.0, "end":2.0,"no_speech_prob":0.01},{"start":2.0,"end":5.0, "no_speech_prob": 0.9},]

    words=[{"word":"Hello", "start":0.2},{"word":"Thanks","start":3.0}]


    segments,words=stt.keep(segments, words)


    assert [s["start"] for s in segments]==[0.0]
    assert [w["word"] for w in words] ==["Hello"]




def test_transcribe(monkeypatch,tmp_path):

    sent={}


    words=[{"word":"Hello","start":0.2, "end":0.6}]
    segment={"start":0.0,"end":2.0, "text":" Hello.","no_speech_prob":0.01}

    body={"segments": [segment], "words":words}



    def post(url,headers,data, files,timeout):
        sent["headers"]=headers
        sent["data"]=dict(data)

        return SimpleNamespace(status_code=200, json=lambda:body)


    monkeypatch.setenv("GROQ_KEY","abc")
    monkeypatch.setattr(stt.requests,"post", post)


    path =tmp_path/"mix.flac"
    path.write_bytes(b"sound")

    out=stt.transcribe(str(path),"en",["Ada Lin"])


    assert out==([{"start":0.0,"end":2.0,"text":" Hello."}],words)


    assert sent["headers"]=={"Authorization": "Bearer abc"}
    assert sent["data"]["language"]=="en"
    assert sent["data"]["prompt"].startswith("Ada Lin, ")
