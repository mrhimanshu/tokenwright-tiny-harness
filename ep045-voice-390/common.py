import os, json, time, urllib.request
def soniox_key():
    return open(os.path.expanduser("~/.config/soniox/key")).read().strip()
def anthropic_key():
    return open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
TTS_REST = "https://tts-rt.soniox.com/tts"
TTS_WS = "wss://tts-rt.soniox.com/tts-websocket"
STT_WS = "wss://stt-rt.soniox.com/transcribe-websocket"
SR = 16000
def tts_rest(text, voice="Adrian", sr=SR, fmt="pcm_s16le"):
    body = json.dumps({"model": "tts-rt-v2", "language": "en", "voice": voice, "audio_format": fmt,
                       "sample_rate": sr, "text": text}).encode()
    req = urllib.request.Request(TTS_REST, data=body, method="POST", headers={
        "Authorization": "Bearer " + soniox_key(), "Content-Type": "application/json", "Accept": "audio/*", "User-Agent": "tokenwright-lab/1.0 (+python)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()
