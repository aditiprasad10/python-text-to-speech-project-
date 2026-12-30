from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import edge_tts
import asyncio
import os
import uuid

app = Flask(__name__)
CORS(app)

AUDIO_DIR = "generated_audio"
os.makedirs(AUDIO_DIR, exist_ok=True)

MAX_CHARS = 500

VOICES = [
    {"id": "en-US-GuyNeural",   "language": "en-US", "gender": "Male",   "label": "English (US) Male"},
    {"id": "en-US-AriaNeural",  "language": "en-US", "gender": "Female", "label": "English (US) Female"},
    {"id": "hi-IN-MadhurNeural","language": "hi-IN", "gender": "Male",   "label": "Hindi Male"},
    {"id": "hi-IN-SwaraNeural", "language": "hi-IN", "gender": "Female", "label": "Hindi Female"},
]

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/api/voices", methods=["GET"])
def voices():
    return jsonify({"success": True, "voices": VOICES})

@app.route("/api/tts", methods=["POST"])
def tts():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    voice = data.get("voice") or "en-US-GuyNeural"

    if not text:
        return jsonify({"success": False, "error": "Text cannot be empty"}), 400
    if len(text) > MAX_CHARS:
        return jsonify({"success": False, "error": f"Text cannot exceed {MAX_CHARS} characters"}), 400

    valid_ids = [v["id"] for v in VOICES]
    if voice not in valid_ids:
        return jsonify({"success": False, "error": "Invalid voice"}), 400

    filename = f"{uuid.uuid4().hex}.mp3"
    filepath = os.path.join(AUDIO_DIR, filename)

    try:
        async def run():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(filepath)
        asyncio.run(run())
    except Exception as e:
        return jsonify({"success": False, "error": f"TTS failed: {str(e)}"}), 500

    return jsonify({
        "success": True,
        "audio_url": f"/audio/{filename}"
    })

@app.route("/audio/<filename>", methods=["GET"])
def serve_audio(filename):
    filepath = os.path.join(AUDIO_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({"success": False, "error": "Audio not found"}), 404
    return send_file(filepath, mimetype="audio/mpeg")

if __name__ == "__main__":
    app.run(port=5000, debug=True)