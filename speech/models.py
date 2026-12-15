import json
import sys
import wave

from pathlib import Path


import numpy as np

import sherpa_onnx



def read(path):
    with wave.open(path,"rb") as f:
        data=f.readframes(f.getnframes())


    return np.frombuffer(data,dtype="<i2").astype(np.float32)/32768




def pad(samples):

    size=160000

    while size<len(samples):
        size+=32000

    return np.pad(samples,(0,size-len(samples)))





def turns(samples,count):

    folder=Path(__file__).parent/"models"


    pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(folder/"segmentation.onnx"),window_shift_ratio=0.2)

    config=sherpa_onnx.OfflineSpeakerDiarizationConfig(

        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(pyannote=pyannote,num_threads=1),

        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(folder/"embedding.onnx"),num_threads=1),

        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=count,threshold=0.5),


        min_duration_on=0.3,
        min_duration_off=0.5,
    )



    result=sherpa_onnx.OfflineSpeakerDiarization(config).process(samples)


    rows=[]

    for r in result.sort_by_start_time():
        rows.append([r.start, r.end,r.speaker])
        
    return rows




def load():
    path=Path(__file__).parent / "models"/"embedding.onnx"

    config=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(path),num_threads=1)
    return sherpa_onnx.SpeakerEmbeddingExtractor(config)


def vector(extractor,samples):

    stream=extractor.create_stream()

    stream.accept_waveform(sample_rate=16000, waveform=samples)
    stream.input_finished()



    if not extractor.is_ready(stream):
        return None


    v =np.array(extractor.compute(stream))

    return (v/np.linalg.norm(v)).tolist()




def voices(samples, turns):

    extractor=load()

    sums={}


    for start,end,n in turns:

        if end-start<1:
            continue

        v=vector(extractor,samples[int(start*16000):int(end*16000)])

        sums[n]=sums.get(n, 0)+np.array(v)*(end-start)



    out={}
    for n,total in sums.items():
        out[n]=(total/np.linalg.norm(total)).tolist()

    return out



def main(argv):

    samples=read(argv[1])
    seconds =len(samples)/16000


    if argv[0]=="voice":
        print(json.dumps({"vector":vector(load(),samples), "seconds":seconds}))
        return



    samples=pad(samples)


    rows=[]
    for start, end,n in turns(samples,int(argv[2])):

        if start<seconds:
            rows.append([start,min(end,seconds),n])

    print(json.dumps({"turns": rows,"vectors":voices(samples,rows)}))


if __name__ =="__main__":
    main(sys.argv[1:])
