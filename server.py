"""Sprint & Sanity Tracker — lightweight API with live sync."""
from __future__ import annotations

import json
import os
import queue
import threading

from flask import Flask, Response, jsonify, request, send_file
from flask_cors import CORS

import excel_io as xl

PORT = int(os.environ.get("PORT", "5088"))
HOST = os.environ.get("HOST", "0.0.0.0")

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

_listeners: list[queue.Queue] = []
_listener_lock = threading.Lock()


def _broadcast(event: str, data: dict | None = None):
    msg = json.dumps({"event": event, "data": data or {}, "version": xl.file_version()})
    with _listener_lock:
        dead = []
        for q in _listeners:
            try:
                q.put_nowait(msg)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _listeners.remove(q)


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/sprints")
def api_sprints():
    return jsonify({"sprints": xl.list_sprints(), "version": xl.file_version()})


@app.get("/api/sheet/<path:sprint>")
def api_sheet(sprint):
    try:
        return jsonify(xl.read_sheet(sprint))
    except KeyError as e:
        return jsonify({"error": str(e)}), 404


@app.get("/api/all")
def api_all():
    return jsonify(xl.read_all())


@app.post("/api/sheet/<path:sprint>")
def api_save_sheet(sprint):
    body = request.get_json(force=True)
    try:
        result = xl.write_sheet(
            sprint,
            body.get("stories", []),
            body.get("checkpoints", []),
            body.get("environment", "QA"),
        )
        _broadcast("updated", {"sprint": sprint})
        return jsonify(result)
    except KeyError as e:
        return jsonify({"error": str(e)}), 404


@app.post("/api/sprint")
def api_create_sprint():
    body = request.get_json(force=True)
    name = body.get("name", "").strip()
    copy_from = body.get("copy_from")
    try:
        result = xl.create_sprint(name, copy_from)
        _broadcast("created", {"sprint": name})
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.delete("/api/sprint/<path:name>")
def api_delete_sprint(name):
    try:
        xl.delete_sprint(name)
        _broadcast("deleted", {"sprint": name})
        return jsonify({"ok": True})
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@app.get("/api/download")
def api_download():
    xl.ensure_workbook()
    return send_file(xl.EXCEL_PATH, as_attachment=True, download_name="Sanity_Sprint_Tracker.xlsx")


@app.get("/api/events")
def api_events():
    def stream():
        q: queue.Queue = queue.Queue(maxsize=50)
        with _listener_lock:
            _listeners.append(q)
        try:
            yield f"data: {json.dumps({'event': 'connected', 'version': xl.file_version()})}\n\n"
            while True:
                try:
                    msg = q.get(timeout=25)
                    yield f"data: {msg}\n\n"
                except queue.Empty:
                    yield f"data: {json.dumps({'event': 'ping', 'version': xl.file_version()})}\n\n"
        finally:
            with _listener_lock:
                if q in _listeners:
                    _listeners.remove(q)

    return Response(stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    xl.ensure_workbook()
    print(f"Sprint Tracker: http://127.0.0.1:{PORT}")
    try:
        from waitress import serve
        serve(app, host=HOST, port=PORT, threads=8)
    except ImportError:
        app.run(host=HOST, port=PORT, threaded=True, debug=False)
