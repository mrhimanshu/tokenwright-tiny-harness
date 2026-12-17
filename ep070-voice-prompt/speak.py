"""Step 2: speak every spoken text (Soniox TTS, voice Juliet, 16 kHz) and transcribe it back with faster-whisper
large-v3-turbo (a strong speech-to-text model) and base.en (a small, fast one). Output: audio/<key>.wav, transcripts.json
usage: python speak.py tts | asr"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/data/projects/Youtube/tools/voice")
AUD = os.path.join(HERE, "audio")
os.makedirs(AUD, exist_ok=True)
SP = json.load(open(os.path.join(HERE, "spoken.json")))
OUT = os.path.join(HERE, "transcripts.json")


def tts():
    import soniox_tts
    def one(k):
        p = os.path.join(AUD, k.replace(":", "_") + ".wav")
        if os.path.exists(p):
            return
        body = {"model": "tts-rt-v2", "language": "en", "voice": "Juliet", "audio_format": "wav", "sample_rate": 16000, "text": SP[k]["spoken"]}
        audio, _ = soniox_tts._req(soniox_tts.TTS_URL, body, method="POST", accept="audio/*")
        assert audio.startswith(b"RIFF"), k
        open(p, "wb").write(audio)
        print("tts", k, len(audio), flush=True)
    with ThreadPoolExecutor(1) as ex:
        list(ex.map(one, sorted(SP)))


def asr():
    from faster_whisper import WhisperModel
    data = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for name in ["large-v3-turbo", "base.en"]:
        repo = "mobiuslabsgmbh/faster-whisper-large-v3-turbo" if name == "large-v3-turbo" else "base.en"
        m = WhisperModel(repo, device="cpu", compute_type="int8", cpu_threads=3)
        for k in sorted(SP):
            kk = f"{k}:{name}"
            if kk in data:
                continue
            t0 = time.time()
            segs, info = m.transcribe(os.path.join(AUD, k.replace(":", "_") + ".wav"), language="en", beam_size=5, vad_filter=False)
            txt = " ".join(s.text.strip() for s in segs)
            data[kk] = dict(text=txt, audio_s=round(info.duration, 1), asr_s=round(time.time() - t0, 1))
            json.dump(data, open(OUT, "w"), indent=1)
            print("asr", kk, data[kk]["audio_s"], data[kk]["asr_s"], flush=True)
    print("ASRDONE")


if __name__ == "__main__":
    {"tts": tts, "asr": asr}[sys.argv[1]]()
