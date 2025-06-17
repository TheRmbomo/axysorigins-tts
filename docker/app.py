import sys
from os.path import exists
from typing import cast, Any, TYPE_CHECKING
import os

if TYPE_CHECKING:
    from celery import Task
    from celery.result import AsyncResult

print("INFO: Starting app...", file=sys.stderr)
from flask import Flask, redirect, request, send_file, Response, render_template

app = Flask(__name__)

print("INFO: Initializing temporary directory...", file=sys.stderr)
import tempfile
tmpdir = tempfile.TemporaryDirectory()

print("INFO: Connecting to redis...", file=sys.stderr)
import redis
r = redis.Redis(
    host='localhost',
    port=6379,
    db=0,
)

@app.route("/")
def index():
    global r
    return render_template("index.html", context={"hello": cast(Any, r.get("hello")).decode()})

@app.route("/", methods=["POST"])
def handler():
    from werkzeug.datastructures import FileStorage

    global tts, r

    filename = request.form.get("filename", "output")
    text = request.form.get("text")
    image: FileStorage | None = request.files.get("image")

    if not text:
        return "Missing 'text'", 400

    import uuid
    id = uuid.uuid4().hex

    cover_path: str | None = None
    if image:
        cover_path = os.path.join(tmpdir.name, f"{id}_cover.jpg")
        image.save(cover_path)

    from tts import process_audio
    task: 'AsyncResult' = cast('Task', process_audio).apply_async(
        task_id=id,
        args=[tmpdir.name, text, filename, cover_path],
    )
    return req(cast(str, task.id))

@app.route("/req/<req_id>")
def req(req_id: str):
    task = task_from_id(req_id)

    if task.ready() and task.successful():
        res = Response()
        res.headers["HX-Redirect"] = f"/download/{task.id}"
        res.headers['HX-Trigger'] = 'closeModal'
        return res
    elif task.state == "FAILURE":
        return render_template("error.html")
    else:
        # PROGRESS
        # progress = task.info["percent"] if task.info else None
        return render_template("progress.html", task=task.id, progress=None)

@app.route("/download/<req_id>")
def download(req_id: str):
    task = task_from_id(req_id)

    if task.ready() and task.successful():
        file = task.result["file"]
        name = task.result["name"]

        if not exists(file):
            return redirect("/")

        return send_file(file, as_attachment=True, download_name=f"{name}.mp3")
    else:
        return redirect("/")

def task_from_id(id: str) -> 'AsyncResult':
    from celery.result import AsyncResult
    from tts import celery as celery_app
    return AsyncResult(id, app=celery_app)

if __name__ == "__main__":
    try:
        ssl = os.getenv("AXYSTTS_SSL")
        if ssl is None:
            raise ValueError("AXYSTTS_SSL is not set.")

        app.run(
            ssl_context=(f'{ssl}.crt', f'{ssl}.key'),
            port=3000,
        )
    finally:
        tmpdir.cleanup()
