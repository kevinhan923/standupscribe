import os

import subprocess

from errors import Stop


def wav(source,target,side=None):

    command=["ffmpeg","-y","-i",source]

    if side is None:
        command+=["-ac", "1"]
    else:
        command+=["-af",f"pan=mono|c0=c{side}"]


    return command + ["-ar", "16000", "-c:a", "pcm_s16le", target]




def run(command):

    done=subprocess.run(command,capture_output=True,timeout=300)

    if done.returncode!=0:
        raise Stop("audio unreadable",True)

    
    return done




def probe(path):

    command=["ffprobe","-v","error","-show_entries","format=duration"]

    out=run(command+["-of","csv=p=0",path]).stdout


    try:
        seconds=float(out)
    except ValueError:
        raise Stop("audio unreadable",True)

    
    if seconds>(45*60):
        raise Stop("audio too long",True)

    
    return seconds




def commands(raw,folder,tracks):

    sides=[("mix",None)]

    if tracks==2:
        sides=[("mic",0),("sys",1)]


    out=[]
    for name,side in sides:
        path=f"{folder}/{name}"
        out.append(wav(raw,path+".wav",side))
        out.append(["ffmpeg","-y","-i", path+".wav", path+".flac"])



    play=["ffmpeg","-y","-i",raw,"-vn","-ac","1","-c:a","aac","-b:a","64k"]

    out.append(play+["-movflags","+faststart",f"{folder}/play.m4a"])
    return out





def convert(files,meeting,folder):

    raw=f"{folder}/raw"


    with open(raw, "wb") as f:
        files.download_to_stream(meeting["audio"]["raw"], f)



    for command in commands(raw,folder,meeting["tracks"]):
        run(command)


    names=["mix"]

    if meeting["tracks"]==2:
        names =["mic","sys"]


    seconds=probe(f"{folder}/{names[0]}.wav")


    tracks={}
    for name in names:
        path=f"{folder}/{name}"
        stt=path+".flac"


        if os.path.getsize(stt)>24000000:
            stt=path+".mp3"
            run(["ffmpeg","-y","-i", path+".wav","-b:a","64k",stt])


        tracks[name]={"wav":path +".wav","stt":stt}



    query={"metadata.kind":"play","metadata.meeting":meeting["_id"]}


    for old in files.find(query):
        files.delete(old._id)


    tag={"kind":"play", "meeting":meeting["_id"]}



    with open(f"{folder}/play.m4a","rb") as f:
        play = files.upload_from_stream("play.m4a",f,metadata=tag)


    return {"seconds":seconds, "play":play, "tracks":tracks}
