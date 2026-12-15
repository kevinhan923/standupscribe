import os

import requests

from errors import Stop


def hint(names):

    terms=(
        "StandupScribe, standup, MongoDB, GridFS, Flask, Docker, "
        "GitHub, Discord, Groq, Whisper, pytest, pull request"
    )

    return ", ".join(names+[terms])[:224]




def keep(segments, words):

    out=[]


    for s in segments:

        if s["no_speech_prob"]>0.6:
            words=[w for w in words if not s["start"]<=w["start"]<s["end"]]
        else:
            out.append(s)

    return out,words





def transcribe(path,language, names):


    form=[
        ("model",os.getenv("STT_MODEL","whisper-large-v3")),

        ("response_format", "verbose_json"),

        ("timestamp_granularities[]","word"),
        ("timestamp_granularities[]","segment"),

        ("prompt", hint(names)),
    ]


    if language!="auto":
        form.append(("language",language))



    try:
        with open(path, "rb") as f:
            reply=requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": "Bearer "+os.environ["GROQ_KEY"]},
                data=form,
                files={"file":f},
                timeout=120,
            )

        data =reply.json()

    except requests.RequestException:
        raise Stop("stt failed")


    if reply.status_code!=200 or "segments" not in data or "words" not in data:
        raise Stop("stt failed")



    segments,words=keep(data["segments"],data["words"])


    out=[]
    for s in segments:
        out.append({"start": s["start"], "end":s["end"],"text": s["text"]})

    return out,words
