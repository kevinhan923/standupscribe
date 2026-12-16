import subprocess

from pathlib import Path

import gridfs
import pytest

from bson import ObjectId

import audio
from errors import Stop



def fake(monkeypatch,seconds):

    def run(command,capture_output,timeout):
        if command[0]=="ffmpeg":
            Path(command[-1]).write_bytes(b"sound")
        return subprocess.CompletedProcess(command,0,seconds)


    monkeypatch.setattr(audio.subprocess,"run",run)




def test_commands():
    lines=[" ".join(c) for c in audio.commands("raw","dir", 2)]


    assert lines==[
        "ffmpeg -y -i raw -ac 1 -ar 16000 -c:a pcm_s16le dir/mix.wav",
        "ffmpeg -y -i dir/mix.wav dir/mix.flac",

        "ffmpeg -y -i raw -af pan=mono|c0=c0 -ar 16000 -c:a pcm_s16le dir/mic.wav",
        "ffmpeg -y -i dir/mic.wav dir/mic.flac",

        "ffmpeg -y -i raw -af pan=mono|c0=c1 -ar 16000 -c:a pcm_s16le dir/sys.wav",
        "ffmpeg -y -i dir/sys.wav dir/sys.flac",

        "ffmpeg -y -i raw -vn -ac 1 -c:a aac -b:a 64k -movflags +faststart dir/play.m4a",
    ]





def test_probe(monkeypatch):

    fake(monkeypatch,b"2700.5\n")

    with pytest.raises(Stop) as stop:
        audio.probe("raw")

    assert stop.value.error=="audio too long"




def test_convert(db,monkeypatch,tmp_path):

    fake(monkeypatch,b"12.5\n")


    files=gridfs.GridFSBucket(db, bucket_name="audio")
    raw=files.upload_from_stream("raw",b"upload")

    meeting={"_id": ObjectId(), "tracks": 1,"audio":{"raw":raw}}


    made=audio.convert(files,meeting, str(tmp_path))


    assert made["seconds"]==12.5
    paths ={"wav":f"{tmp_path}/mix.wav","stt":f"{tmp_path}/mix.flac"}

    assert made["tracks"]=={"mix":paths}
    assert files.open_download_stream(made["play"]).read()==b"sound"
