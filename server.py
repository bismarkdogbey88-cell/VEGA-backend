"""VEGA web backend. Created by Bismark Dogbey | NEXTECH
Run:  python server.py          (web + wake word)
      python server.py --text   (web only, no microphone)
"""
import threading, webbrowser
from pathlib import Path
from flask import Flask, abort, jsonify, request, send_from_directory

import vega

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
PORT = 5000
app = Flask(__name__, static_folder=None)
events = []                       # chat shown in the browser
brain_lock = threading.Lock()     # one request to Claude at a time

_say, _ask = vega.say, vega.ask


def say(text):                    # record everything VEGA says
    events.append({"who": "vega", "text": text})
    _say(text)


def ask(question):                # record every question, typed or spoken
    with brain_lock:
        events.append({"who": "you", "text": question})
        return _ask(question)


vega.say, vega.ask = say, ask


@app.before_request
def only_this_computer():
    # This server controls your PC, so block other websites from calling it.
    if request.host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
        abort(403)
    if request.path.startswith("/api/") and request.headers.get("X-Vega") != "1":
        abort(403)


@app.get("/")
def home():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/<path:name>")
def assets(name):
    return send_from_directory(FRONTEND, name)


@app.post("/api/command")
def command():
    text = str((request.get_json(silent=True) or {}).get("text", "")).strip()
    if not text:
        return jsonify(error="Empty command"), 400
    say(vega.ask(text))
    return jsonify(ok=True)


@app.get("/api/events")
def get_events():
    after = request.args.get("after", 0, type=int)
    return jsonify(events=events[after:], total=len(events))


@app.get("/api/status")
def status():
    return jsonify(status=vega.system_status())


if __name__ == "__main__":
    if not vega.TEXT_MODE:
        threading.Thread(target=vega.main, daemon=True).start()
    url = f"http://127.0.0.1:{PORT}"
    threading.Timer(1, webbrowser.open, args=[url]).start()
    print(f"VEGA is at {url}\n{vega.CREDIT}")
    app.run(host="127.0.0.1", port=PORT)
