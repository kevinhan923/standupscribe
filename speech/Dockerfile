FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ADD --checksum=sha256:24615ee884c897d9d2ba09bb4d30da6bb1b15e685065962db5b02e76e4996488 \
    https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2 \
    /tmp/segmentation.tar.bz2
RUN python -m tarfile -e /tmp/segmentation.tar.bz2 /tmp \
    && mkdir models \
    && mv /tmp/sherpa-onnx-pyannote-segmentation-3-0/model.onnx models/segmentation.onnx \
    && rm -r /tmp/segmentation.tar.bz2 /tmp/sherpa-onnx-pyannote-segmentation-3-0
ADD --checksum=sha256:53cab20ba8f2eb2f6e2d89ecc18e88ef3222169b61b4419cbc13666744a4574b \
    https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx \
    models/embedding.onnx

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

STOPSIGNAL SIGINT

CMD ["python", "worker.py"]
