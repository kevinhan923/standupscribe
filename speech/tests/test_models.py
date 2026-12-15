import json
import wave

from types import SimpleNamespace

import models


class Diarizer:

    def __init__(self,config):
        self.config=config


    def process(self, samples):
        return self

    def sort_by_start_time(self):
        return [SimpleNamespace(start=0.5,end=2.0, speaker=0)]




class Extractor:

    def __init__(self,config):
        self.config =config

    def create_stream(self):
        return self


    def accept_waveform(self,sample_rate,waveform):
        self.samples=waveform

    def input_finished(self):
        pass

    def is_ready(self,stream):
        return True


    def compute(self, stream):
        return [0.0,2.0]





def sound(tmp_path):
    path=str(tmp_path/"mix.wav")


    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16000)

        f.writeframes(bytes(96000))

    return path




def test_split(monkeypatch,capsys,tmp_path):

    monkeypatch.setattr(models.sherpa_onnx,"OfflineSpeakerDiarization",Diarizer)
    monkeypatch.setattr(models.sherpa_onnx, "SpeakerEmbeddingExtractor",Extractor)


    models.main(["split",sound(tmp_path), "2"])

    out=json.loads(capsys.readouterr().out)


    assert out=={"turns": [[0.5,2.0,0]], "vectors":{"0":[0.0,1.0]}}



def test_voice(monkeypatch,capsys, tmp_path):

    monkeypatch.setattr(models.sherpa_onnx,"SpeakerEmbeddingExtractor",Extractor)

    models.main(["voice",sound(tmp_path)])

    out =json.loads(capsys.readouterr().out)

    assert out=={"vector":[0.0, 1.0],"seconds":3.0}
