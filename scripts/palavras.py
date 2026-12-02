"""Re-transcreve o inicio do C1998 (0-31 s, que o Whisper pulou) e lista palavras com tempo e confianca."""
import json, os, sys
from faster_whisper import WhisperModel

OUT = r"C:\CAMINHO\DO\PROJETO\_CLAUDE\decupagem"
tr = json.load(open(os.path.join(OUT, "transcricao.json"), encoding="utf-8"))
if not any(s["start"] < 30 and "lindo" in s["text"] for s in tr["C1998.MP4"]["segs"]):
    m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    segs, _ = m.transcribe(os.path.join(OUT, r"wav\C1998_ini.wav"), language="pt", word_timestamps=True,
                           condition_on_previous_text=False, no_speech_threshold=0.9, log_prob_threshold=None)
    ini = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
            "words": [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)} for w in s.words]}
           for s in segs]
    resto = [s for s in tr["C1998.MP4"]["segs"] if s["start"] >= 30.5]
    tr["C1998.MP4"]["segs"] = ini + resto
    json.dump(tr, open(os.path.join(OUT, "transcricao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for clip in sys.argv[1:]:
    print(f"\n=== {clip}")
    for s in tr[clip]["segs"]:
        print("  " + " ".join(f"{w['w']}({w['s']:.2f}{'' if w['p'] > 0.6 else ' ?' + str(w['p'])})" for w in s["words"]))
