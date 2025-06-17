import sys
from typing import Any, TYPE_CHECKING
import os
import subprocess

modelName = "tts_models/en/ljspeech/tacotron2-DDC"
# vocoderPath = "/root/.local/share/tts/vocoder_models/en/ljspeech/hifigan_v2"

if TYPE_CHECKING:
    print("INFO: Importing TTS types...", file=sys.stderr)
    from TTS.api import TTS

tts: 'TTS | None' = None

print("INFO: Initializing task queue...", file=sys.stderr)
from celery import Celery, Task
celery = Celery(
    'tts',
    broker=os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    backend=os.getenv('CELERY_BACKEND_URL', 'redis://localhost:6379/0'),
)
celery.conf.result_expires = 60*60

def init_tts() -> 'TTS':
    print("INFO: Importing TTS...", file=sys.stderr)
    from TTS.api import TTS
    print("INFO: Initializing TTS model...", file=sys.stderr)
    return TTS(
        model_name=modelName,
        # vocoder_path=vocoderPath,
        progress_bar=False,
    )

@celery.task(bind=True)
def process_audio(
    task: Task, tmpdir: str, text: str, filename: str, cover_path: str | None
):
    global tts, r

    # Coqui TTS does not provide progress for audio generation
    task.update_state(state="PROGRESS", meta={"percent": None})

    wav_path = os.path.join(tmpdir, f"{task.request.id}.wav")
    mp3_path = os.path.join(tmpdir, f"{task.request.id}.mp3")

    # Generate TTS
    if tts is None:
        tts = init_tts()

    tts.tts_to_file(text=text, file_path=wav_path)

    command: Any

    # Convert to MP3 (with optional image)
    if cover_path:
        command = [
            "ffmpeg", "-y",
            "-i", wav_path,
            "-i", cover_path,
            "-map", "0:a", "-map", "1:v",
            "-c:a", "libmp3lame",
            # "-c:v", "jpeg",
            # "-id3v2_version", "3",
            "-metadata:s:v", "title=Album cover",
            mp3_path
        ]
    else:
        command = [
            "ffmpeg", "-y",
            "-i", wav_path,
            "-c:a", "libmp3lame",
            mp3_path
        ]

    subprocess.run(command)

    return {
        "name": filename,
        "file": mp3_path,
    }
