#!/usr/bin/env python3
"""Fábrica de figurinhas do WhatsApp.

Rode:  ./abrir.command   (ou: .venv/bin/python server.py)
Abre http://localhost:8790 (só no seu computador). Você manda um vídeo, ou uma foto + um áudio,
e sai:
  - figurinha.webp  (figurinha animada, 512x512)
  - som.ogg         (o som; a ponte zap/ junta os dois numa "figurinha com som" do WhatsApp)
  - video.mp4       (o mesmo trecho com som, pra mandar como vídeo)
"""
import json, os, re, shutil, socket, subprocess, sys, tempfile, time, uuid, glob
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from PIL import Image, ImageDraw, ImageFont

try:  # fotos HEIC do iPhone (opcional)
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC = True
except Exception:
    HEIC = False

PASTA = os.path.dirname(os.path.abspath(__file__))
TRAB = os.path.join(PASTA, "trabalho")      # vídeos enviados
SAIDA = os.path.join(PASTA, "figurinhas")   # resultados
PORTA = int(os.environ.get("FIGURINHA_PORTA", 8790))
PORTA_ZAP = int(os.environ.get("FIGURINHA_PORTA_ZAP", 8791))
MAX_DUR = 10.0         # WhatsApp: figurinha animada até 10 s
MAX_BYTES = 500_000    # WhatsApp: figurinha animada até 500 KB
# fonte estilo meme: Impact (Mac/Windows) ou uma negrita comum no Linux
FONTES = ["/System/Library/Fonts/Supplemental/Impact.ttf", "/Library/Fonts/Impact.ttf",
          os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "impact.ttf"),
          "/usr/share/fonts/truetype/msttcorefonts/Impact.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
FONTE = next((f for f in FONTES if os.path.exists(f)), None)

os.makedirs(TRAB, exist_ok=True)
os.makedirs(SAIDA, exist_ok=True)


def run(cmd, **kw):
    """subprocess.run que nunca herda a entrada do app.

    Aberto pelo iniciar.py, o servidor recebe um "cano" de entrada (pra fechar junto).
    No Windows o ffmpeg herdava esse cano e ficava esperando ler dele pra sempre.
    """
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("timeout", 600)   # nada pode deixar a tela girando pra sempre
    if cmd and os.path.basename(str(cmd[0])).lower().startswith("ffmpeg") and "-nostdin" not in cmd:
        cmd = [cmd[0], "-nostdin", *cmd[1:]]
    try:
        return subprocess.run(cmd, **kw)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Demorou demais pra processar. Tente um arquivo/trecho menor ou feche e abra o app de novo.")


def _acha_ffmpeg():
    """Usa o ffmpeg que vem com o app (pacote imageio-ffmpeg); se não tiver, o do sistema."""
    if os.environ.get("FIGURINHA_FFMPEG"):
        return os.environ["FIGURINHA_FFMPEG"]
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


FFMPEG = _acha_ffmpeg()


def _codificador_video():
    """libx264 quando existe (quase sempre); senão outro H.264 (ex.: ffmpeg-free do Fedora)."""
    try:
        lista = run([FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace").stdout
    except OSError:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"]
    if " libx264 " in lista:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"]
    for nome in ("libopenh264", "h264_videotoolbox", "h264_mf"):
        if f" {nome} " in lista:
            return ["-c:v", nome, "-b:v", "2M"]
    return ["-c:v", "mpeg4", "-q:v", "4"]


VIDEO = _codificador_video()


def roda(cmd, timeout=300):
    try:
        r = run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Demorou demais pra processar. Tente um trecho menor ou feche e abra o app de novo.")
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1500:])
    return r.stdout


def info_video(caminho):
    """Lê tamanho, duração, rotação e se tem som, pela própria saída do ffmpeg (não precisa de ffprobe)."""
    r = run([FFMPEG, "-hide_banner", "-i", caminho], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    txt = r.stderr
    v = None
    for linha in txt.splitlines():
        if re.search(r"Stream #\d+:\d+.*?: Video:", linha) and "attached pic" not in linha:
            v = re.search(r"\b(\d{2,5})x(\d{2,5})\b", linha)
            if v:
                break
    if not v:
        raise RuntimeError("Esse arquivo não tem vídeo.")
    w, h = int(v.group(1)), int(v.group(2))
    rot = re.search(r"rotation of (-?[\d.]+) degrees", txt) or re.search(r"\brotate\s*:\s*(-?\d+)", txt)
    if rot and abs(round(float(rot.group(1)))) % 180 == 90:
        w, h = h, w
    d = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0.0
    tem_audio = re.search(r"Stream #\d+:\d+.*?: Audio:", txt) is not None
    return {"w": w, "h": h, "dur": dur, "audio": tem_audio}


def png_texto(texto, posicao, caminho):
    """Desenha o texto (estilo meme: branco com contorno preto) num PNG 512x512 transparente."""
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    if not texto.strip():
        img.save(caminho)
        return
    d = ImageDraw.Draw(img)
    tam = 72
    while tam > 20:
        try:
            fonte = ImageFont.truetype(FONTE, tam)
        except (OSError, TypeError, AttributeError):
            fonte = ImageFont.load_default(size=tam)
        # quebra em linhas que caibam em 480 px
        linhas, atual = [], ""
        for palavra in texto.split():
            teste = (atual + " " + palavra).strip()
            if d.textlength(teste, font=fonte) <= 480 or not atual:
                atual = teste
            else:
                linhas.append(atual)
                atual = palavra
        linhas.append(atual)
        alt_linha = tam * 1.1
        if len(linhas) * alt_linha <= 200 and all(d.textlength(l, font=fonte) <= 490 for l in linhas):
            break
        tam -= 4
    total = len(linhas) * alt_linha
    y = 14 if posicao == "cima" else 512 - total - 18
    borda = max(3, tam // 14)
    for l in linhas:
        x = (512 - d.textlength(l, font=fonte)) / 2
        d.text((x, y), l, font=fonte, fill="white", stroke_width=borda, stroke_fill="black")
        y += alt_linha
    img.save(caminho)


def filtro_video(p, info, fps):
    """Monta o filtro: trecho -> quadrado (corte ou inteiro com fundo) -> 512x512 -> texto."""
    if p["modo"] == "inteiro":
        base = ("scale=512:512:force_original_aspect_ratio=decrease,format=rgba,"
                "pad=512:512:(ow-iw)/2:(oh-ih)/2:color=black@0")
    else:
        W, H = info["w"], info["h"]
        for k, padrao in (("cx", 0.0), ("cy", 0.0), ("cs", 1.0)):
            try:
                p[k] = float(p.get(k))
                if p[k] != p[k]:  # NaN
                    raise ValueError
            except (TypeError, ValueError):
                p[k] = padrao
        lado = max(16, min(W, H, round(p["cs"] * min(W, H))))
        x = max(0, min(W - lado, round(p["cx"] * W)))
        y = max(0, min(H - lado, round(p["cy"] * H)))
        base = f"crop={lado}:{lado}:{x}:{y},scale=512:512,format=rgba"
    if p.get("velocidade", 1) != 1:
        base = f"setpts=PTS/{p['velocidade']}," + base
    return f"[0:v]fps={fps},{base}[b];[b][1:v]overlay=0:0[v]" if fps else f"[0:v]{base}[b];[b][1:v]overlay=0:0[v]"


def quadros_do_video(entrada, filtro, max_quadros):
    """Tira os quadros (512x512 RGBA) direto pra memória, sem gravar imagens no disco."""
    lado = 512 * 512 * 4
    r = run([FFMPEG, "-v", "error", *entrada, "-filter_complex", filtro, "-map", "[v]", "-frames:v", str(max_quadros),
             "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-800:] or "Falha ao ler o vídeo.")
    dados = r.stdout
    return [Image.frombytes("RGBA", (512, 512), dados[i:i + lado]) for i in range(0, len(dados) - lado + 1, lado)]


# (pula quadros, qualidade) — do mais bonito pro mais leve
DEGRAUS = [(1, 80), (1, 65), (1, 50), (1, 36), (2, 42), (2, 30), (3, 26), (4, 20), (5, 14)]


def salva_webp(quadros, ms, destino):
    """Grava a figurinha animada no maior capricho que caiba em 500 KB.

    Em vez de codificar tudo várias vezes (lento em PC fraco), estima o tamanho com uma
    amostra contínua no modo rápido e só codifica de verdade uma vez (às vezes duas).
    Devolve (coube, quadros_por_segundo).
    """
    import io
    estatica = len(quadros) <= 2
    degraus = [(1, q) for q in (85, 70, 55, 40, 28)] if estatica else DEGRAUS
    n = len(quadros)

    def estima(passo, qual):
        seq = quadros[::passo]
        meio = max(0, len(seq) // 2 - 12)
        amostra = seq[meio:meio + 24]
        b = io.BytesIO()
        amostra[0].save(b, "WEBP", save_all=True, append_images=amostra[1:], duration=ms * passo, loop=0, quality=qual, method=0)
        return b.tell() / len(amostra) * len(seq) * 0.82   # o modo caprichado comprime ~18% a mais

    inicio = 0
    if not estatica:
        # o tamanho só diminui de um degrau pro próximo: busca binária pelo primeiro que cabe
        lo, hi = 0, len(degraus) - 1
        while lo < hi:
            meio = (lo + hi) // 2
            if estima(*degraus[meio]) <= MAX_BYTES * 0.85:
                hi = meio
            else:
                lo = meio + 1
        inicio = lo
    for passo, qual in degraus[inicio:]:
        seq = quadros[::passo]
        seq[0].save(destino, "WEBP", save_all=True, append_images=seq[1:], duration=ms * (passo if not estatica else 1),
                    loop=0, quality=qual, method=4)
        if os.path.getsize(destino) <= MAX_BYTES:
            return True, round(1000 / (ms * passo))
    return False, round(1000 / (ms * passo))


def fazer(p, etapa=lambda s: None):
    origem = os.path.join(TRAB, p["id"])
    if not re.fullmatch(r"[0-9a-f]{32}\.\w{1,5}", p["id"]) or not os.path.exists(origem):
        raise RuntimeError("Vídeo não encontrado, mande de novo.")
    info = info_video(origem)
    ini = max(0.0, float(p["inicio"]))
    vel = float(p.get("velocidade", 1))
    dur_orig = min(float(p["fim"]) - ini, MAX_DUR * vel)
    if dur_orig <= 0.1:
        raise RuntimeError("Trecho muito curto.")
    p["velocidade"] = vel
    nome = time.strftime("%Y%m%d-%H%M%S")
    tmp = tempfile.mkdtemp(prefix="fig-")
    try:
        txt = os.path.join(tmp, "texto.png")
        png_texto(p.get("texto", ""), p.get("posTexto", "baixo"), txt)
        entrada = ["-ss", f"{ini:.3f}", "-t", f"{dur_orig:.3f}", "-i", origem, "-i", txt]

        etapa("Cortando o vídeo…")
        # 1) vídeo com som (quadrado, fundo preto se for "inteiro")
        mp4 = os.path.join(SAIDA, f"{nome}-video.mp4")
        filtro = filtro_video(p, info, None) + ";[v]format=yuv420p[vo]"
        if p["modo"] == "inteiro":  # mp4 não tem transparência: fundo preto
            filtro = filtro.replace("color=black@0", "color=black")
        cmd = [FFMPEG, "-y", "-v", "error", *entrada, "-filter_complex", filtro, "-map", "[vo]"]
        afiltro = []
        if info["audio"]:
            if vel != 1:
                v = vel
                while v > 2:
                    afiltro.append("atempo=2"); v /= 2
                while v < 0.5:
                    afiltro.append("atempo=0.5"); v /= 0.5
                afiltro.append(f"atempo={v:.4f}")
            cmd += ["-map", "0:a:0"] + (["-af", ",".join(afiltro)] if afiltro else []) + ["-c:a", "aac", "-b:a", "128k"]
        cmd += [*VIDEO, "-movflags", "+faststart", mp4]
        roda(cmd)

        # 1b) som da figurinha: Ogg/Opus mono 48 kHz (o formato que o WhatsApp usa), com fade nas pontas
        ogg = None
        if info["audio"]:
            ogg = os.path.join(SAIDA, f"{nome}-som.ogg")
            dur_final = dur_orig / vel
            af = (afiltro + [f"afade=t=in:d=0.02", f"afade=t=out:st={max(0, dur_final - 0.12):.3f}:d=0.12"])
            roda([FFMPEG, "-y", "-v", "error", "-ss", f"{ini:.3f}", "-t", f"{dur_orig:.3f}", "-i", origem,
                  "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "48000", "-af", ",".join(af),
                  "-c:a", "libopus", "-b:a", "64k", "-application", "audio", "-map_metadata", "-1", "-f", "ogg", ogg])

        # 2) figurinha animada .webp (sem som), espremendo até caber em 500 KB
        webp = os.path.join(SAIDA, f"{nome}-figurinha.webp")
        etapa("Separando os quadros…")
        todos = quadros_do_video(entrada, filtro_video(p, info, 15), int(MAX_DUR * 15))
        if not todos:
            raise RuntimeError("Não saiu nenhum quadro desse trecho.")
        etapa("Montando a figurinha…")
        ok, fps = salva_webp(todos, round(1000 / 15), webp)
        tam = os.path.getsize(webp)
        return {
            "webp": "/saida/" + os.path.basename(webp), "mp4": "/saida/" + os.path.basename(mp4),
            "kbWebp": round(tam / 1000), "kbMp4": round(os.path.getsize(mp4) / 1000),
            "cabe": ok, "fps": fps, "segundos": round(dur_orig / vel, 1), "temAudio": info["audio"],
            "zap": {"webp": os.path.basename(webp), "ogg": os.path.basename(ogg) if ogg else None,
                    "duracaoMs": round(dur_orig / vel * 1000)},
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- foto + áudio
ID_OK = r"[0-9a-f]{32}\.\w{1,5}"


def recebe_foto(caminho):
    """Abre a foto (inclusive HEIC do iPhone), deita na posição certa e guarda como PNG."""
    from PIL import ImageOps
    if caminho.lower().endswith((".heic", ".heif")) and not HEIC and sys.platform == "darwin":
        png = caminho + ".png"
        r = run(["sips", "-s", "format", "png", caminho, "--out", png], capture_output=True)
        if r.returncode != 0:
            raise RuntimeError("Não consegui ler essa foto HEIC.")
        os.remove(caminho)
        caminho = png
    try:
        with Image.open(caminho) as im:
            img = ImageOps.exif_transpose(im).convert("RGBA")
    except Exception:
        if caminho.lower().endswith((".heic", ".heif")):
            raise RuntimeError("Não consegui abrir essa foto HEIC. Exporte como JPG e tente de novo.")
        raise RuntimeError("Não consegui ler esse arquivo como foto.")
    finally:
        os.remove(caminho)
    img.thumbnail((2048, 2048), Image.LANCZOS)
    fid = f"{uuid.uuid4().hex}.png"
    img.save(os.path.join(TRAB, fid))
    return {"id": fid, "w": img.width, "h": img.height}


def recebe_audio(caminho):
    """Lê o áudio (ou o som de um vídeo), faz uma cópia que qualquer navegador toca e o desenho da onda."""
    import array
    r = run([FFMPEG, "-v", "error", "-i", caminho, "-map", "0:a:0", "-ac", "1", "-ar", "4000",
                        "-f", "s16le", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        os.remove(caminho)
        raise RuntimeError("Não achei som nesse arquivo.")
    amostras = array.array("h", r.stdout[: len(r.stdout) // 2 * 2])
    dur = len(amostras) / 4000
    n = 800
    passo = max(1, len(amostras) // n)
    picos = [max(1, max(map(abs, amostras[i:i + passo]))) for i in range(0, len(amostras), passo)][:n]
    topo = max(picos) or 1
    roda([FFMPEG, "-y", "-v", "error", "-i", caminho, "-map", "0:a:0", "-vn", "-c:a", "aac", "-b:a", "128k",
          "-movflags", "+faststart", caminho + ".ouvir.m4a"])
    return {"id": os.path.basename(caminho), "dur": dur, "onda": [round(p / topo, 3) for p in picos]}


def quadros_efeito(base, efeito):
    """Gera os quadros (512x512, 15/s) de um ciclo do efeito em cima da foto já cortada."""
    import math
    if efeito == "parada":
        # 2 quadros quase iguais: a figurinha com som precisa ser animada
        b = base.copy()
        px = b.getpixel((0, 0))
        b.putpixel((0, 0), px[:3] + ((px[3] + 1) % 256,))
        return [base, b], 1000
    quadros = []
    n = {"pulsando": 15, "tremendo": 6, "balancando": 20}.get(efeito, 15)
    for i in range(n):
        t = i / n
        q = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        if efeito == "tremendo":
            img = base.resize((480, 480), Image.LANCZOS)
            dx, dy = [(-10, 4), (8, -6), (-4, -10), (10, 8), (-8, 10), (4, -4)][i]
            q.alpha_composite(img, (16 + dx, 16 + dy))
        elif efeito == "balancando":
            img = base.resize((440, 440), Image.LANCZOS).rotate(9 * math.sin(2 * math.pi * t), Image.BICUBIC, expand=True)
            q.alpha_composite(img, ((512 - img.width) // 2, (512 - img.height) // 2))
        else:  # pulsando
            lado = round(512 * (0.9 + 0.1 * (0.5 + 0.5 * math.sin(2 * math.pi * t))))
            img = base.resize((lado, lado), Image.LANCZOS)
            q.alpha_composite(img, ((512 - lado) // 2, (512 - lado) // 2))
        quadros.append(q)
    return quadros, round(1000 / 15)


def fazer_foto(p, etapa=lambda s: None):
    foto = os.path.join(TRAB, str(p.get("foto", "")))
    if not re.fullmatch(ID_OK, p.get("foto", "")) or not os.path.exists(foto):
        raise RuntimeError("Foto não encontrada, mande de novo.")
    aud = p.get("audio")
    if aud and (not re.fullmatch(ID_OK, aud) or not os.path.exists(os.path.join(TRAB, aud))):
        raise RuntimeError("Áudio não encontrado, mande de novo.")
    img = Image.open(foto).convert("RGBA")
    W, H = img.size
    if p.get("modo") == "inteiro":
        img.thumbnail((512, 512), Image.LANCZOS)
        base = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        base.alpha_composite(img, ((512 - img.width) // 2, (512 - img.height) // 2))
    else:
        def num(k, padrao):
            try:
                v = float(p.get(k))
                return v if v == v else padrao
            except (TypeError, ValueError):
                return padrao
        lado = max(16, min(W, H, round(num("cs", 1) * min(W, H))))
        x = max(0, min(W - lado, round(num("cx", 0) * W)))
        y = max(0, min(H - lado, round(num("cy", 0) * H)))
        base = img.crop((x, y, x + lado, y + lado)).resize((512, 512), Image.LANCZOS)

    nome = time.strftime("%Y%m%d-%H%M%S")
    tmp = tempfile.mkdtemp(prefix="fig-")
    try:
        txt = os.path.join(tmp, "texto.png")
        png_texto(p.get("texto", ""), p.get("posTexto", "baixo"), txt)
        camada = Image.open(txt).convert("RGBA")
        quadros, ms = quadros_efeito(base, p.get("efeito", "parada"))
        quadros = [Image.alpha_composite(q, camada) for q in quadros]

        # som: o trecho escolhido, em Ogg/Opus mono 48 kHz (formato do WhatsApp)
        ogg = mp4 = None
        dur = 3.0
        if aud:
            origem = os.path.join(TRAB, aud)
            ini = max(0.0, float(p.get("inicio", 0)))
            dur = min(float(p.get("fim", ini + 3)) - ini, MAX_DUR)
            if dur <= 0.1:
                raise RuntimeError("Trecho de áudio muito curto.")
            ogg = os.path.join(SAIDA, f"{nome}-som.ogg")
            roda([FFMPEG, "-y", "-v", "error", "-ss", f"{ini:.3f}", "-t", f"{dur:.3f}", "-i", origem,
                  "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "48000",
                  "-af", f"afade=t=in:d=0.02,afade=t=out:st={max(0, dur - 0.12):.3f}:d=0.12",
                  "-c:a", "libopus", "-b:a", "64k", "-application", "audio", "-map_metadata", "-1", "-f", "ogg", ogg])

            # vídeo com som (a foto mexendo + o áudio), pra mandar como vídeo normal
            for i, q in enumerate(quadros):
                q.save(os.path.join(tmp, f"q{i:04d}.png"))
            mp4 = os.path.join(SAIDA, f"{nome}-video.mp4")
            roda([FFMPEG, "-y", "-v", "error", "-loop", "1", "-framerate", f"{1000 / ms:.4f}",
                  "-i", os.path.join(tmp, "q%04d.png"), "-i", ogg,
                  "-filter_complex", "color=black:s=512x512:r=30[f];[0:v]fps=30[q];[f][q]overlay=0:0,format=yuv420p[v]",
                  "-map", "[v]", "-map", "1:a", "-t", f"{dur:.3f}", *VIDEO, "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", mp4])

        webp = os.path.join(SAIDA, f"{nome}-figurinha.webp")
        etapa("Montando a figurinha…")
        ok, _ = salva_webp(quadros, ms, webp)
        return {
            "webp": "/saida/" + os.path.basename(webp), "mp4": "/saida/" + os.path.basename(mp4) if mp4 else None,
            "kbWebp": round(os.path.getsize(webp) / 1000), "kbMp4": round(os.path.getsize(mp4) / 1000) if mp4 else 0,
            "cabe": ok, "fps": round(1000 / ms), "segundos": round(dur, 1), "temAudio": bool(aud),
            "zap": {"webp": os.path.basename(webp), "ogg": os.path.basename(ogg) if ogg else None,
                    "duracaoMs": round(dur * 1000)},
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


HOSTS_YT = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be"}


def tempo_do_link(q):
    """Lê ?t=42 / 1m30s / 90s do link (o "começar em" do YouTube)."""
    t = (q.get("t") or q.get("start") or [""])[0]
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?", t)
    if not t or not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def baixa_link(url, etapa=lambda s: None):
    """Baixa um vídeo do YouTube (até 720p, H.264 + AAC) com o yt-dlp e devolve como se fosse enviado."""
    url = url.strip()
    p = urlparse(url if "://" in url else "https://" + url)
    if p.scheme not in ("http", "https") or (p.hostname or "").lower() not in HOSTS_YT:
        raise RuntimeError("Cole um link do YouTube (youtube.com ou youtu.be).")
    url = p.geturl()
    etapa("Baixando do YouTube… (vídeo longo demora mais)")
    vid = f"{uuid.uuid4().hex}.mp4"
    destino = os.path.join(TRAB, vid)
    node = shutil.which("node") or next(iter(glob.glob(os.path.join(PASTA, ".ferramentas", "node*", "bin", "node"))
                                             + glob.glob(os.path.join(PASTA, ".ferramentas", "node*", "node.exe"))), None) or next(iter(sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")))[-1:]), None)
    cmd = [sys.executable, "-m", "yt_dlp", "--ffmpeg-location", FFMPEG, "--no-playlist", "--no-progress", "--no-warnings", "--max-filesize", "800M",
           "-f", "bv*[height<=720][vcodec^=avc1]+ba[ext=m4a]/b[height<=720][vcodec^=avc1]/bv*[height<=720]+ba/b[height<=720]/b",
           "--merge-output-format", "mp4", "--remux-video", "mp4", "--print", "after_move:title",
           "-o", destino, url]
    if node and os.path.exists(node):
        cmd[3:3] = ["--js-runtimes", f"node:{node}"]
    r = run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    if r.returncode != 0 or not os.path.exists(destino):
        erro = (r.stderr.strip().splitlines() or ["erro desconhecido"])[-1]
        if "Private video" in erro or "Sign in" in erro:
            erro = "Esse vídeo é privado ou pede login."
        raise RuntimeError("Não consegui baixar: " + erro[-300:])
    # o arquivo que o yt-dlp junta às vezes não toca no Safari: reorganiza num MP4 comum (sem reconverter)
    arrumado = destino + ".tmp.mp4"
    if run([FFMPEG, "-v", "error", "-y", "-i", destino, "-c", "copy", "-movflags", "+faststart",
                       "-brand", "mp42", arrumado]).returncode == 0:
        os.replace(arrumado, destino)
    info = info_video(destino)
    titulo =(r.stdout.strip().splitlines() or [""])[-1]
    return {"id": vid, **info, "titulo": titulo[:120], "inicio": tempo_do_link(parse_qs(p.query))}


def zap(metodo, caminho, dados=None):
    """Fala com a ponte do WhatsApp (zap/enviar.mjs) em 127.0.0.1:8791."""
    import urllib.request, urllib.error
    segredo = os.environ.get("FIGURINHA_SEGREDO", "")
    req = urllib.request.Request(f"http://127.0.0.1:{PORTA_ZAP}{caminho}", method=metodo,
                                 data=json.dumps(dados).encode() if dados is not None else None,
                                 headers={"X-Figurinha": segredo, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
    except (urllib.error.URLError, OSError):
        return 503, {"estado": "desligado", "erro": "A ponte do WhatsApp não está rodando (abra pelo abrir.command)."}


# ───────────────────────── tarefas em segundo plano
# Nenhum pedido do navegador fica aberto muito tempo: antivírus (ex.: McAfee) e afins derrubam
# conexões longas até em localhost (WinError 10053). O navegador inicia a tarefa e pergunta
# "já terminou?" com pedidos curtinhos, repetindo sozinho se algum cair.
import threading, traceback
JOBS, UPS, TRAVA = {}, {}, threading.Lock()
LOG = os.path.join(TRAB, "erros.log")
HEX32 = r"[0-9a-f]{32}"


def registra_erro(onde, e):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 2_000_000:
            os.replace(LOG, LOG + ".antigo")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} · {onde}\n{''.join(traceback.format_exception(e))}")
    except OSError:
        pass


def amigavel(e):
    if isinstance(e, (ConnectionError, TimeoutError)):
        return "A conexão foi cortada no meio. Tente de novo (se repetir, o antivírus pode estar bloqueando o app)."
    return str(e) or e.__class__.__name__


def inicia_job(jid, nome, func):
    """Começa (ou reaproveita, se o navegador repetiu o pedido) uma tarefa em segundo plano."""
    with TRAVA:
        if jid in JOBS:
            return
        JOBS[jid] = {"estado": "rodando", "etapa": "", "t0": time.time()}
        for velho in [k for k, v in JOBS.items() if time.time() - v["t0"] > 3600]:
            JOBS.pop(velho, None)

    def corre():
        try:
            res = func(lambda txt: JOBS[jid].update(etapa=txt))
            JOBS[jid].update(estado="pronto", resultado=res)
        except Exception as e:
            registra_erro(nome, e)
            JOBS[jid].update(estado="erro", erro=amigavel(e))
    threading.Thread(target=corre, daemon=True).start()


def termina_envio(up, tipo, etapa):
    with TRAVA:
        u = UPS.pop(up, None)
    if not u:
        raise RuntimeError("O envio do arquivo se perdeu. Mande de novo.")
    final = os.path.join(TRAB, f"{up}.{u['ext']}")
    os.replace(u["arq"], final)
    if tipo == "video":
        etapa("Lendo o vídeo…")
        try:
            return {"id": os.path.basename(final), **info_video(final)}
        except Exception:
            os.remove(final)
            raise RuntimeError("Não consegui ler esse arquivo como vídeo.")
    etapa("Lendo o arquivo…")
    return recebe_foto(final) if tipo == "foto" else recebe_audio(final)


def faz_previa(vid):
    """Versão H.264 leve pra o navegador mostrar vídeos que ele não toca (ex.: HEVC do iPhone)."""
    origem = os.path.join(TRAB, vid)
    if not re.fullmatch(ID_OK, vid) or not os.path.exists(origem):
        raise RuntimeError("Vídeo não encontrado, mande de novo.")
    prev = origem + ".previa.mp4"
    if not os.path.exists(prev):
        tmp = prev + ".tmp.mp4"
        roda([FFMPEG, "-y", "-v", "error", "-i", origem, "-vf", "scale=-2:'min(720,ih)'", *VIDEO, "-c:a", "aac",
              "-movflags", "+faststart", tmp], timeout=600)
        os.replace(tmp, prev)
    return {"ok": True}


def tarefa_zap(dados):
    cod, d = zap("POST", "/enviar", dados)
    if cod != 200:
        raise RuntimeError(d.get("erro") or f"erro {cod}")
    return d


class Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        e = sys.exc_info()[1]
        if isinstance(e, (ConnectionError, TimeoutError)):
            return   # o navegador (ou um antivírus) cortou a conexão: o navegador repete sozinho
        registra_erro("servidor", e)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def manda(self, cod, corpo, tipo="application/json"):
        if isinstance(corpo, (dict, list)):
            corpo = json.dumps(corpo).encode()
        self.send_response(cod)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(corpo)
        except (ConnectionError, TimeoutError):
            pass   # conexão cortada: o navegador pergunta de novo

    def host_ok(self):
        # só responde a quem chamou por localhost/127.0.0.1 (bloqueia "DNS rebinding" de sites maliciosos)
        return re.fullmatch(rf"(localhost|127\.0\.0\.1):{PORTA}", self.headers.get("Host", "")) is not None

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        if not self.host_ok():
            return self.manda(403, {"erro": "proibido"})
        if u.path == "/job":
            jid = parse_qs(u.query).get("id", [""])[0]
            j = JOBS.get(jid)
            if not j:
                return self.manda(404, {"erro": "Essa tarefa não existe mais (o app foi reiniciado?). Tente de novo."})
            resp = {k: v for k, v in j.items() if k != "t0"}
            resp["seg"] = round(time.time() - j["t0"])
            return self.manda(200, resp)
        if u.path == "/zap/estado":
            cod, d = zap("GET", "/estado")
            return self.manda(200 if cod in (200, 503) else cod, d)
        if u.path in ("/", "/index.html"):
            return self.manda(200, open(os.path.join(PASTA, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if u.path == "/video":
            vid = parse_qs(u.query).get("id", [""])[0]
            arq = os.path.join(TRAB, vid)
            if re.fullmatch(r"[0-9a-f]{32}\.mp4", vid) and os.path.isfile(arq):
                tam = os.path.getsize(arq)
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(tam))
                self.end_headers()
                with open(arq, "rb") as f:
                    shutil.copyfileobj(f, self.wfile, 1 << 20)
                return
        if u.path == "/previa":
            # o navegador não tocou o vídeo original (ex.: HEVC do iPhone no Chrome): converte pra H.264 leve
            vid = parse_qs(u.query).get("id", [""])[0]
            origem = os.path.join(TRAB, vid)
            if re.fullmatch(r"[0-9a-f]{32}\.\w{1,5}", vid) and os.path.exists(origem):
                prev = origem + ".previa.mp4"
                if not os.path.exists(prev):
                    roda([FFMPEG, "-y", "-v", "error", "-i", origem, "-vf", "scale=-2:'min(720,ih)'",
                          *VIDEO, "-c:a", "aac",
                          "-movflags", "+faststart", prev])
                corpo = open(prev, "rb").read()
                return self.manda(200, corpo, "video/mp4")
        if u.path in ("/foto", "/audio"):
            fid = parse_qs(u.query).get("id", [""])[0]
            if re.fullmatch(ID_OK, fid):
                arq = os.path.join(TRAB, fid) + (".ouvir.m4a" if u.path == "/audio" else "")
                if os.path.isfile(arq):
                    return self.manda(200, open(arq, "rb").read(), "audio/mp4" if u.path == "/audio" else "image/png")
        if u.path.startswith("/saida/"):
            nome = os.path.basename(u.path)
            arq = os.path.join(SAIDA, nome)
            if os.path.isfile(arq):
                tipo = "image/webp" if nome.endswith(".webp") else "video/mp4"
                corpo = open(arq, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(corpo)))
                if "baixar" in parse_qs(u.query):
                    self.send_header("Content-Disposition", f'attachment; filename="{nome}"')
                self.end_headers()
                return self.wfile.write(corpo)
        self.manda(404, {"erro": "não achei"})

    def do_POST(self):
        u = urlparse(self.path)
        # só aceita pedidos vindos da própria página do app (bloqueia outros sites)
        origem = self.headers.get("Origin")
        if origem not in (None, f"http://localhost:{PORTA}", f"http://127.0.0.1:{PORTA}") or \
                not re.fullmatch(rf"(localhost|127\.0\.0\.1):{PORTA}", self.headers.get("Host", "")):
            return self.manda(403, {"erro": "proibido"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            q = parse_qs(u.query)
            jid = q.get("job", [""])[0]
            if u.path == "/parte":
                up, i = q.get("up", [""])[0], int(q.get("i", ["-1"])[0])
                ext = re.sub(r"[^a-z0-9]", "", q.get("ext", ["bin"])[0].lower())[:5] or "bin"
                if not re.fullmatch(HEX32, up) or n > 16 << 20:
                    raise RuntimeError("Pedaço inválido.")
                corpo = self.rfile.read(n)
                with TRAVA:
                    st = UPS.setdefault(up, {"ext": ext, "prox": 0, "bytes": 0, "arq": os.path.join(TRAB, f"{up}.{ext}.parte")})
                    if i == st["prox"]:
                        if st["bytes"] + len(corpo) > 1_500_000_000:
                            raise RuntimeError("Arquivo grande demais.")
                        with open(st["arq"], "ab") as f:
                            f.write(corpo)
                        st["prox"] += 1
                        st["bytes"] += len(corpo)
                    elif i > st["prox"]:
                        raise RuntimeError("Pedaço fora de ordem.")
                    # i < prox: pedaço repetido (o navegador reenviou), já guardado
                return self.manda(200, {"ok": True, "prox": st["prox"]})
            if jid:
                if not re.fullmatch(HEX32, jid):
                    raise RuntimeError("Tarefa inválida.")
                dados = json.loads(self.rfile.read(n) or b"{}")
                func = {
                    "/fim": lambda et: termina_envio(dados.get("up", ""), dados.get("tipo", ""), et),
                    "/fazer": lambda et: fazer(dados, et),
                    "/fazerFoto": lambda et: fazer_foto(dados, et),
                    "/link": lambda et: baixa_link(dados.get("url", ""), et),
                    "/zap/enviar": lambda et: tarefa_zap(dados),
                    "/previa": lambda et: faz_previa(dados.get("id", "")),
                }.get(u.path)
                if not func:
                    return self.manda(404, {"erro": "não achei"})
                inicia_job(jid, u.path, func)
                return self.manda(200, {"job": jid})
            if u.path == "/zap/enviar":
                cod, d = zap("POST", "/enviar", json.loads(self.rfile.read(n)))
                return self.manda(cod, d)
            if u.path == "/zap/sair":
                cod, d = zap("POST", "/sair", {})
                return self.manda(cod, d)
            if u.path == "/enviar":
                if n > 1_500_000_000:
                    raise RuntimeError("Vídeo grande demais.")
                ext = re.sub(r"[^a-z0-9]", "", (parse_qs(u.query).get("ext", ["mp4"])[0]).lower())[:5] or "mp4"
                vid = f"{uuid.uuid4().hex}.{ext}"
                caminho = os.path.join(TRAB, vid)
                with open(caminho, "wb") as f:
                    resta = n
                    while resta > 0:
                        bloco = self.rfile.read(min(1 << 20, resta))
                        if not bloco:
                            break
                        f.write(bloco)
                        resta -= len(bloco)
                try:
                    info = info_video(caminho)
                except Exception:
                    os.remove(caminho)
                    raise RuntimeError("Não consegui ler esse arquivo como vídeo.")
                return self.manda(200, {"id": vid, **info})
            if u.path in ("/enviarFoto", "/enviarAudio"):
                if n > 300_000_000:
                    raise RuntimeError("Arquivo grande demais.")
                ext = re.sub(r"[^a-z0-9]", "", (parse_qs(u.query).get("ext", ["bin"])[0]).lower())[:5] or "bin"
                caminho = os.path.join(TRAB, f"{uuid.uuid4().hex}.{ext}")
                with open(caminho, "wb") as f:
                    resta = n
                    while resta > 0:
                        bloco = self.rfile.read(min(1 << 20, resta))
                        if not bloco:
                            break
                        f.write(bloco)
                        resta -= len(bloco)
                return self.manda(200, recebe_foto(caminho) if u.path == "/enviarFoto" else recebe_audio(caminho))
            if u.path == "/fazerFoto":
                return self.manda(200, fazer_foto(json.loads(self.rfile.read(n))))
            if u.path == "/link":
                return self.manda(200, baixa_link(json.loads(self.rfile.read(n)).get("url", "")))
            if u.path == "/fazer":
                p = json.loads(self.rfile.read(n))
                return self.manda(200, fazer(p))
        except (ConnectionError, TimeoutError):
            return   # conexão cortada: o navegador repete o pedido
        except Exception as e:
            registra_erro(u.path, e)
            return self.manda(400, {"erro": amigavel(e)})
        self.manda(404, {"erro": "não achei"})


def ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return None


if __name__ == "__main__":
    # limpa vídeos enviados com mais de 1 dia
    for f in glob.glob(os.path.join(TRAB, "*")):
        try:
            if time.time() - os.path.getmtime(f) > 86400:
                os.remove(f)
        except OSError:
            pass
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if os.environ.get("FIGURINHA_FECHA_JUNTO") == "1":
        # aberto pelo iniciar.py: quando ele fecha, o "cano" de entrada fecha e o app fecha junto
        def vigia():
            try:
                sys.stdin.buffer.read()
            finally:
                os._exit(0)
        import threading
        threading.Thread(target=vigia, daemon=True).start()
    srv = Servidor(("127.0.0.1", PORTA), H)
    if os.environ.get("FIGURINHA_FECHA_JUNTO") != "1":
        print(f"Figurinhas rodando em http://localhost:{PORTA}")
        print("Pra parar: Ctrl+C")
    if "--sem-abrir" not in sys.argv:
        import webbrowser
        webbrowser.open(f"http://localhost:{PORTA}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
