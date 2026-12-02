"""Decupagem da camera (PESSOA) -> FCP7 XML (xmeml v4) para o Premiere.

Audio: a camera grava a mesma voz nos 2 canais (dual-mono, L-R = -65 dB).
Cada clipe usa SO o canal 1 numa trilha MONO (centralizada) -> sem voz dobrada.
O <file> declara video E audio, e video/audio da camera ficam linkados.
Video: camera girada na gravacao -> rotacao -90 e escala 50% (3840x2160 -> 1080x1920).
"""
import json, os, subprocess, wave
import numpy as np
from urllib.parse import quote

RAIZ = os.environ.get("PROJETO_RAIZ", r"C:\CAMINHO\DO\PROJETO")
DEC = os.path.join(RAIZ, r"_CLAUDE\decupagem")
SAIDA = os.path.join(RAIZ, r"_CLAUDE\xml\PROJETO_decupagem_v02.xml")
FPS = 30000 / 1001
tr = json.load(open(os.path.join(DEC, "transcricao.json"), encoding="utf-8"))

def words(clip):
    return [w for s in tr[clip + ".MP4"]["segs"] for w in s["words"]]

_rms = {}
def rms(clip):
    if clip not in _rms:
        with wave.open(os.path.join(DEC, "wav", clip + ".wav")) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        hop = 160  # 10 ms @16k
        n = len(a) // hop
        _rms[clip] = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-9)
    return _rms[clip]

def quiet(clip, lo, hi):
    """ponto mais silencioso (janela de 30 ms) entre lo e hi segundos"""
    r = rms(clip)
    a, b = max(0, int(lo * 100)), min(len(r) - 3, int(hi * 100))
    if b <= a:
        return (lo + hi) / 2
    sm = np.convolve(r, np.ones(3) / 3, mode="same")
    return (a + int(np.argmin(sm[a:b]))) / 100

def seg(clip, t0, t1, rotulo, inicio=None, texto_extra=""):
    """t0/t1 = inicio da 1a palavra / inicio da ultima palavra do trecho (como na transcricao).
    inicio = ponto de entrada fixo (s), quando a fala comeca antes do que o Whisper marcou."""
    ws = words(clip)
    i0 = min(range(len(ws)), key=lambda i: abs(ws[i]["s"] - t0))
    i1 = min(range(len(ws)), key=lambda i: abs(ws[i]["s"] - t1))
    prev_e = ws[i0 - 1]["e"] if i0 > 0 else 0.0
    next_s = ws[i1 + 1]["s"] if i1 + 1 < len(ws) else ws[i1]["e"] + 1.0
    a = inicio if inicio is not None else quiet(clip, max(prev_e + 0.02, ws[i0]["s"] - 0.35), ws[i0]["s"] - 0.04)
    b = quiet(clip, ws[i1]["e"] + 0.08, min(next_s - 0.02, ws[i1]["e"] + 0.45))
    texto = (texto_extra + " " if texto_extra else "") + " ".join(w["w"] for w in ws[i0 : i1 + 1])
    return {"clip": clip, "in": round(a * FPS), "out": round(b * FPS), "rotulo": rotulo, "texto": texto}

# ---------------- decupagem ----------------
ENTRADA = [seg("C1996", 1.96, 8.68, "ENTRADA")]
OFF = [
    seg("C1998", 0.86, 7.02, "OFF 1 - abertura"),
    seg("C1998", 7.52, 17.52, "OFF 2 - metragem"),
    seg("C1998", 114.72, 119.12, "OFF 3 - quartos"),
    seg("C1998", 119.86, 125.02, "OFF 4 - sala"),
    seg("C1998", 125.60, 128.78, "OFF 5 - cozinha"),
    seg("C1998", 130.08, 136.54, "OFF 6 - area gourmet"),
    seg("C1998", 137.34, 141.38, "OFF 7 - lavabo e dispensa"),
    # 145.7 s e uma tentativa cortada ("Pensando na modern-"); a frase limpa comeca em 147.75 s
    seg("C1998", 148.98, 154.00, "OFF 8 - modernidade e tomadas", inicio=147.62, texto_extra="Pensando na modernidade,"),
    seg("C1998", 154.80, 157.60, "OFF 9 - garagem"),
]
FIM = [seg("C2002", 3.88, 12.62, "ENCERRAMENTO")]

ALT = [
    seg("C1994", 1.82, 7.46, "ALT ENTRADA - C1994 (ela caminha ate a camera)"),
    seg("C1994", 1.82, 15.96, "ALT ENTRADA - C1994 completa (com 3 quartos + vem conferir)"),
    seg("C1995", 3.06, 10.42, "ALT ENTRADA - C1995 (fala MARCA 2x)"),
    seg("C1998", 18.12, 22.38, "ALT OFF quartos - take 1 (travada em imovel)"),
    seg("C1998", 23.04, 28.42, "ALT OFF sala - take 1"),
    seg("C1998", 43.96, 49.22, "ALT OFF sala - take 2"),
    seg("C1998", 49.90, 56.76, "ALT OFF cozinha - take 2 (momentos especiais)"),
    seg("C1998", 57.94, 65.58, "ALT OFF modernidade - take 1 (repete dia a dia)"),
    seg("C1998", 66.48, 69.42, "ALT OFF garagem - take 1"),
    seg("C1998", 158.24, 166.08, "ALT OFF fechamento falado no off"),
    seg("C2001", 6.82, 16.56, "ALT ENCERRAMENTO - C2001"),
]

# ---------------- XML ----------------
def probe(clip):
    p = os.path.join(RAIZ, r"01.brutos\CAMERA", clip + ".MP4")
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())

def url(clip):
    full = (RAIZ + r"\01.brutos\CAMERA\\" + clip + ".MP4").replace("\\\\", "\\").replace("\\", "/")
    return "file://localhost/" + quote(full, safe="/:")

RATE = "<rate><timebase>30</timebase><ntsc>TRUE</ntsc></rate>"
_dur = {}
def dur(clip):
    if clip not in _dur:
        _dur[clip] = round(probe(clip) * FPS)
    return _dur[clip]

def file_xml(clip, done):
    fid = f"file-{clip}"
    if fid in done:
        return f'<file id="{fid}"/>'
    done.add(fid)
    return (f'<file id="{fid}"><name>{clip}.MP4</name><pathurl>{url(clip)}</pathurl>{RATE}<duration>{dur(clip)}</duration>'
            f'<timecode>{RATE}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>'
            '<media><video><samplecharacteristics>' + RATE + '<width>3840</width><height>2160</height>'
            '<anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video>'
            # igual ao que o Premiere exporta: um bloco <audio> por canal da fonte
            + "".join('<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics>'
                      f'<channelcount>1</channelcount><layout>stereo</layout><audiochannel><sourcechannel>{ch}</sourcechannel>'
                      f'<channellabel>{lab}</channellabel></audiochannel></audio>' for ch, lab in ((1, "left"), (2, "right")))
            + '</media></file>')

MOTION = ('<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory>'
          '<effecttype>motion</effecttype><mediatype>video</mediatype>'
          '<parameter authoringApp="PremierePro"><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>50</value></parameter>'
          '<parameter authoringApp="PremierePro"><parameterid>rotation</parameterid><name>Rotation</name><valuemin>-8640</valuemin><valuemax>8640</valuemax><value>-90</value></parameter>'
          '<parameter authoringApp="PremierePro"><parameterid>center</parameterid><name>Center</name><value><horiz>0</horiz><vert>0</vert></value></parameter>'
          '</effect></filter>')

def build_sequence(name, blocos, sid):
    """blocos: lista de (segmento, tem_video). Retorna xml da sequence + plano."""
    done = set()
    v, a, marks, plano = [], [], [], []
    t = 0
    vi = ai = 0
    for s, has_video in blocos:
        L = s["out"] - s["in"]
        c = s["clip"]
        ai += 1
        aid = f"{sid}-a{ai}"
        links = ""
        if has_video:
            vi += 1
            vid = f"{sid}-v{vi}"
            links = (f'<link><linkclipref>{vid}</linkclipref><mediatype>video</mediatype><trackindex>1</trackindex><clipindex>{vi}</clipindex></link>'
                     f'<link><linkclipref>{aid}</linkclipref><mediatype>audio</mediatype><trackindex>1</trackindex><clipindex>{ai}</clipindex><groupindex>1</groupindex></link>')
            v.append(f'<clipitem id="{vid}"><masterclipid>masterclip-{c}</masterclipid><name>{c}.MP4</name><enabled>TRUE</enabled><duration>{dur(c)}</duration>{RATE}'
                     f'<start>{t}</start><end>{t+L}</end><in>{s["in"]}</in><out>{s["out"]}</out>{file_xml(c, done)}{MOTION}{links}</clipitem>')
        a.append(f'<clipitem id="{aid}" premiereChannelType="mono"><masterclipid>masterclip-{c}</masterclipid><name>{c}.MP4</name><enabled>TRUE</enabled><duration>{dur(c)}</duration>{RATE}'
                 f'<start>{t}</start><end>{t+L}</end><in>{s["in"]}</in><out>{s["out"]}</out>{file_xml(c, done)}'
                 f'<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>{links}</clipitem>')
        com = s["texto"].replace("&", "e").replace("<", "").replace(">", "")
        marks.append(f'<marker><name>{s["rotulo"]}</name><comment>{c} - {com}</comment><in>{t}</in><out>-1</out></marker>')
        plano.append({**s, "seq_in": t, "seq_s": round(t / FPS, 2), "dur_s": round(L / FPS, 2)})
        t += L
    xml = (f'<sequence id="{sid}"><name>{name}</name><duration>{t}</duration>{RATE}'
           f'<timecode>{RATE}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>'
           f'<media><video><format><samplecharacteristics>{RATE}<width>1080</width><height>1920</height><anamorphic>FALSE</anamorphic>'
           '<pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></format>'
           f'<track>{"".join(v)}<enabled>TRUE</enabled><locked>FALSE</locked></track><track><enabled>TRUE</enabled><locked>FALSE</locked></track></video>'
           '<audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format>'
           '<outputs><group><index>1</index><numchannels>1</numchannels><downmix>0</downmix><channel><index>1</index></channel></group>'
           '<group><index>2</index><numchannels>1</numchannels><downmix>0</downmix><channel><index>2</index></channel></group></outputs>'
           # igual ao Premiere: trilha "Stereo" com clipe mono (canal 1), balance no centro
           f'<track PannerCurrentValue="0.5" PannerName="Balance" currentExplodedTrackIndex="0" totalExplodedTrackCount="1" premiereTrackType="Stereo">'
           f'{"".join(a)}<enabled>TRUE</enabled><locked>FALSE</locked><outputchannelindex>1</outputchannelindex></track>'
           '<track PannerCurrentValue="0.5" PannerName="Balance" currentExplodedTrackIndex="0" totalExplodedTrackCount="1" premiereTrackType="Stereo">'
           '<enabled>TRUE</enabled><locked>FALSE</locked><outputchannelindex>2</outputchannelindex></track></audio></media>'
           f'{"".join(marks)}</sequence>')
    return xml, plano, t

blocos = [(s, True) for s in ENTRADA] + [(s, False) for s in OFF] + [(s, True) for s in FIM]
seq1, plano1, d1 = build_sequence("PROJETO_decupado_v02", blocos, "seq1")
seq2, plano2, d2 = build_sequence("PROJETO_alternativos_v02", [(s, s["clip"] != "C1998") for s in ALT], "seq2")

xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4"><project><name>PROJETO_decupagem_v02</name><children>'
       + seq1 + seq2 + '</children></project></xmeml>')
os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
open(SAIDA, "w", encoding="utf-8").write(xml)
json.dump({"decupado": plano1, "alternativos": plano2}, open(os.path.join(DEC, "plano_v01.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for nome, pl, d in (("DECUPADO", plano1, d1), ("ALTERNATIVOS", plano2, d2)):
    print(f"\n{nome}: {d/FPS:.2f}s")
    for p in pl:
        print(f"  {p['seq_s']:6.2f}s  {p['clip']}  {p['in']/FPS:7.2f}-{p['out']/FPS:7.2f}  ({p['dur_s']:.2f}s)  {p['rotulo']}: {p['texto']}")

