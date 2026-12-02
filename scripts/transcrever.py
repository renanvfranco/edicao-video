"""Transcreve os clipes da camera (canal 1, voz mono) com timestamps por palavra."""
import json, os, subprocess, sys
from faster_whisper import WhisperModel

RAIZ = os.environ.get("PROJETO_RAIZ", r"C:\CAMINHO\DO\PROJETO")
CAM = os.path.join(RAIZ, r"01.brutos\CAMERA")
OUT = os.path.join(RAIZ, r"_CLAUDE\decupagem")
WAV = os.path.join(OUT, "wav")
os.makedirs(WAV, exist_ok=True)

model = WhisperModel("large-v3", device="cuda", compute_type="float16")
res = {}
for f in sorted(os.listdir(CAM)):
    if not f.upper().endswith(".MP4"):
        continue
    src = os.path.join(CAM, f)
    wav = os.path.join(WAV, f[:-4] + ".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", "pan=mono|c0=c0", "-ar", "16000", wav], check=True)
    segs, info = model.transcribe(wav, language="pt", word_timestamps=True, beam_size=5,
                                  vad_filter=False, condition_on_previous_text=False,
                                  initial_prompt="Nome da pessoa, marca, produto, bairro.")
    out = []
    for s in segs:
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "words": [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)} for w in s.words]})
    res[f] = {"dur": info.duration, "segs": out}
    print(f"\n=== {f} ({info.duration:.1f}s)")
    for s in out:
        print(f"[{s['start']:6.2f}-{s['end']:6.2f}] {s['text']}")
    sys.stdout.flush()
json.dump(res, open(os.path.join(OUT, "transcricao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
