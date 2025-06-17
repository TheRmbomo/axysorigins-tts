# === Stage 1 ===
# FROM public.ecr.aws/lambda/python:3.10 AS builder
FROM python:3.10-slim AS builder

WORKDIR /app

# Install dependencies
RUN apt-get update \
	&& apt-get install -y build-essential curl git tar gzip libsndfile1 \
	&& apt clean && rm -rf /var/lib/apt/lists/*

# COPY tts-model/* /models/tts_models/en/ljspeech/tacotron2-DDC/
# COPY tts-vocoder/* /models/vocoder_models/en/ljspeech/hifigan_v2/

RUN curl -L -o ffmpeg.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz \
	&& mkdir /ffmpeg \
	&& tar -xJf ffmpeg.tar.xz -C /usr/local/bin/ --strip-components=1 \
	&& rm ffmpeg.tar.xz \
	&& chmod +x /usr/local/bin/ffmpeg /usr/local/bin/ffprobe

# Copy requirements and install
RUN pip install --upgrade pip && pip install --no-cache-dir "TTS==0.20.*"
COPY requirements.txt .
RUN pip install --upgrade --no-cache-dir -r requirements.txt


# === Stage 2 ===
# FROM public.ecr.aws/lambda/python:3.10
FROM python:3.10-slim

WORKDIR /app

# Install minimal system deps
RUN apt-get update \
	&& apt-get install -y libsndfile1 \
	&& apt clean && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_APP=app \
    FLASK_ENV=production \
    CELERY_BROKER_URL=redis://redis:6379/0 \
    CELERY_BACKEND_URL=redis://redis:6379/0

COPY --from=builder /usr/local /usr/local
# COPY --from=builder /ffmpeg/ffmpeg /usr/local/bin/ffmpeg
# COPY --from=builder /ffmpeg/ffprobe /usr/local/bin/ffprobe
# COPY --from=builder /models/ /root/.local/share/tts/
COPY tts-model/* /root/.local/share/tts/tts_models/en/ljspeech/tacotron2-DDC/

COPY templates/ .
COPY app.py .
COPY tts.py .

# Create non-root users
RUN groupadd -r tts_app && useradd -r -g tts_app tts_app
RUN groupadd -r worker && useradd -r -g worker worker

CMD ["flask", "run", "--host=0.0.0.0"]
