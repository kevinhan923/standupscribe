import json
import subprocess
import sys

from pathlib import Path

from errors import Stop



def call(args,limit):

    command=[sys.executable, str(Path(__file__).parent/"models.py")]+args


    try:
        done=subprocess.run(command,stdout=subprocess.PIPE, timeout=limit)
    except subprocess.TimeoutExpired:
        raise Stop("diarization failed")


    if done.returncode!=0:
        raise Stop("diarization failed")

    try:
        return json.loads(done.stdout)
    except ValueError:
        raise Stop("diarization failed")




def split(wav,count,seconds):
    out=call(["split",wav, str(count)],max(seconds/2, 300))


    turns=[]
    for start,end,n in out["turns"]:
        turns.append({"start": start, "end": end,"n":n})



    vectors={}
    for n,v in out["vectors"].items():
        vectors[int(n)]=v

    return turns,vectors





def clusters(turns):

    totals={}

    for t in turns:
        totals[t["n"]]=totals.get(t["n"],0) + t["end"]-t["start"]


    out=[]

    for n in sorted(totals):
        item={"n":n,"speaker":None,"score": None,"second":None,"flag":True}

        item["seconds"]=round(totals[n],1)
        out.append(item)

    return out
