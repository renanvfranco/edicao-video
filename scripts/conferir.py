"""Confere o XML: estrutura (video/audio/links), monta o audio da sequencia decupada a partir
dos proprios in/out do XML e re-transcreve para checar se nenhuma palavra foi cortada."""
import os, subprocess, xml.etree.ElementTree as ET
from urllib.parse import unquote
from faster_whisper import WhisperModel

RAIZ = os.environ.get("PROJETO_RAIZ", r"C:\CAMINHO\DO\PROJETO")
X = os.path.join(RAIZ, r"_CLAUDE\xml\PROJETO_decupagem_v01.xml")
OUT = os.path.join(RAIZ, r"_CLAUDE\decupagem")
FPS = 30000 / 1001

root = ET.parse(X).getroot()
paths = {}
for f in root.iter("file"):
    p = f.find("pathurl")
    if p is not None:
        local = unquote(p.text.replace("file://localhost/", ""))
        assert os.path.exists(local), local
        assert f.find("media/audio/channelcount").text == "2"
        paths[f.get("id")] = local
print("arquivos ok:", len(paths))

for seq in root.iter("sequence"):
    vt = seq.findall("media/video/track")
    at = seq.findall("media/audio/track")
    vc = [c for t in vt for c in t.findall("clipitem")]
    ac = [c for t in at for c in t.findall("clipitem")]
    ids = {c.get("id") for c in vc + ac}
    for c in vc + ac:
        for l in c.findall("link"):
            assert l.find("linkclipref").text in ids
    for c in ac:
        assert c.find("sourcetrack/trackindex").text == "1"
    print(f"{seq.find('name').text}: {len(vc)} clipes de video, {len(ac)} de audio, "
          f"{int(seq.find('duration').text)/FPS:.2f}s, trilhas audio: {[t.get('premiereTrackType') for t in at]}")

# audio da sequencia decupada (canal 1), na ordem do XML
seq = next(root.iter("sequence"))
fid = {}
for f in root.iter("file"):
    if f.find("pathurl") is not None:
        fid[f.get("id")] = paths[f.get("id")]
partes = []
for i, c in enumerate(seq.findall("media/audio/track")[0].findall("clipitem")):
    a, b = int(c.find("in").text) / FPS, int(c.find("out").text) / FPS
    src = fid[c.find("file").get("id")]
    o = os.path.join(OUT, "wav", f"seq_{i:02d}.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.4f}", "-to", f"{b:.4f}", "-i", src, "-af", "pan=mono|c0=c0", "-ar", "48000", o], check=True)
    partes.append(o)
lista = os.path.join(OUT, "wav", "lista.txt")
open(lista, "w", encoding="utf-8").write("".join(f"file '{os.path.basename(p)}'\n" for p in partes))
prev = os.path.join(OUT, "previa_audio_decupado_v01.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, prev], check=True)

m = WhisperModel("large-v3", device="cuda", compute_type="float16")
segs, _ = m.transcribe(prev, language="pt", condition_on_previous_text=False, word_timestamps=True)
print("\nRE-TRANSCRICAO DA PREVIA:")
for s in segs:
    print(f"[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}")
