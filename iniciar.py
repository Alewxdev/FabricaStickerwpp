#!/usr/bin/env python3
"""Abre a Fábrica de Figurinhas (Windows, Mac e Linux). Na primeira vez, instala o que falta.

Normalmente você não roda isto direto: use o atalho do seu sistema
(abrir-windows.bat, abrir-mac.command ou abrir-linux.sh), que baixa um Python
só pro app se precisar e depois chama este arquivo.

Opções:
  --sim             responde "sim" pra tudo (sem perguntas)
  --so-instalar     só instala, não abre o app
  --sem-navegador   abre o app sem abrir o navegador
  --reinstalar      reinstala as bibliotecas
"""
import hashlib, json, os, platform, secrets, shutil, socket, ssl, subprocess, sys, tarfile, time, urllib.request, \
    webbrowser, zipfile

PASTA = os.path.dirname(os.path.abspath(__file__))
FERR = os.path.join(PASTA, ".ferramentas")
PORTA = int(os.environ.get("FIGURINHA_PORTA", 8790))
PORTA_ZAP = int(os.environ.get("FIGURINHA_PORTA_ZAP", 8791))
WIN, MAC = os.name == "nt", sys.platform == "darwin"
ARGS = set(sys.argv[1:])
SIM = "--sim" in ARGS

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass
if WIN:
    os.system("")  # liga as cores no terminal do Windows
    # Clicar na janela preta liga a "seleção rápida" do Windows, que CONGELA quem tentar escrever
    # nela (o app parece travado até apertar uma tecla). Desliga isso só nesta janela.
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        entrada = k32.GetStdHandle(-10)
        modo = ctypes.c_uint32()
        if k32.GetConsoleMode(entrada, ctypes.byref(modo)):
            k32.SetConsoleMode(entrada, (modo.value | 0x0080) & ~0x0040)   # EXTENDED_FLAGS, sem QUICK_EDIT
    except Exception:
        pass


def cor(c, t):
    return f"\033[{c}m{t}\033[0m"


def ok(t): print(cor("32", "✓ " + t))
def aviso(t): print(cor("33", t))
def titulo(t): print("\n" + cor("1;32", t))


def falha(t):
    print("\n" + cor("31", "✗ " + t))
    if sys.stdin.isatty() and not SIM:
        input("\nAperte Enter pra fechar…")
    sys.exit(1)


def pergunta(t):
    if SIM or not sys.stdin.isatty():
        return True
    return input(cor("33", t + " [S/n] ")).strip().lower() not in ("n", "nao", "não", "no")


# pip aguentando internet instável e sem avisos que assustam (ex.: "yt-dlp.exe is not on PATH")
PIP = ["--disable-pip-version-check", "--no-warn-script-location", "--retries", "10", "--timeout", "60", "--progress-bar", "on"]


def roda(cmd, **kw):
    if os.environ.get("FIG_DETALHES") == "1":  # mostra os comandos (pra quem quer ver/depurar)
        print(cor("2", "  $ " + " ".join(cmd)))
    return subprocess.run(cmd, **kw).returncode == 0


def porta_ocupada(p):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", p)) == 0


PORTATIL = os.path.normcase(os.path.abspath(sys.executable)).startswith(os.path.normcase(FERR))


def py_venv():
    if PORTATIL:  # Python baixado só pro app: instala as bibliotecas direto nele
        return sys.executable
    return os.path.join(PASTA, ".venv", "Scripts" if WIN else "bin", "python.exe" if WIN else "python")


# ------------------------------------------------------------------ ffmpeg
def confere_ffmpeg(py):
    """O ffmpeg vem pelo pacote imageio-ffmpeg (não precisa instalar nada no sistema)."""
    r = subprocess.run([py, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import server; print(server.FFMPEG)", PASTA],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=PASTA)
    ff = (r.stdout.strip().splitlines() or [""])[-1]
    teste = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace") if ff and (os.path.exists(ff) or shutil.which(ff)) else None
    if not teste or "libopus" not in teste.stdout:
        falha("Não achei um ffmpeg que funcione neste computador.\n"
              "Instale o ffmpeg pelo gerenciador de pacotes (ex.: sudo apt install ffmpeg) e abra de novo.")
    return ff


# ------------------------------------------------------------------ Python (.venv)
def prepara_python():
    py = py_venv()
    req = open(os.path.join(PASTA, "requirements.txt"), "rb").read()
    marca = os.path.join(FERR if PORTATIL else os.path.join(PASTA, ".venv"), ".instalado-python")
    assinatura = hashlib.sha256(req + sys.version.encode()).hexdigest()
    if os.path.exists(py) and os.path.exists(marca) and open(marca).read() == assinatura and "--reinstalar" not in ARGS:
        return py
    titulo("Instalando as bibliotecas de Python (só na primeira vez)…")
    if not os.path.exists(py):
        if subprocess.run([sys.executable, "-m", "venv", os.path.join(PASTA, ".venv")]).returncode != 0 \
                or not os.path.exists(py):
            shutil.rmtree(os.path.join(PASTA, ".venv"), ignore_errors=True)
            if shutil.which("apt-get"):
                v = f"python{sys.version_info.major}.{sys.version_info.minor}-venv"
                if pergunta(f"Falta o pacote {v}. Posso instalar? (sudo apt-get install -y {v})") and \
                        roda(["sudo", "apt-get", "install", "-y", v]):
                    return prepara_python()
            falha("Não consegui criar o ambiente de Python (.venv). No Linux, instale o pacote python3-venv.")
    print("Baixando ~60 MB (com internet lenta pode levar alguns minutos; a barra mostra o andamento).")
    if not roda([py, "-m", "pip", "install", *PIP, "-r", os.path.join(PASTA, "requirements.txt")]):
        falha("A internet caiu ou ficou instável durante o download.\n"
              "Feche esta janela e abra o app de novo: ele tenta outra vez (o que já baixou não baixa de novo).")
    # fotos HEIC do iPhone: opcional, se não tiver pra este computador, segue sem
    try:
        if subprocess.run([py, "-m", "pip", "install", *PIP, "pillow-heif"], capture_output=True, timeout=300).returncode == 0:
            ok("suporte a fotos HEIC do iPhone")
    except subprocess.TimeoutExpired:
        pass
    with open(marca, "w") as f:
        f.write(assinatura)
    with open(os.path.join(os.path.dirname(marca), ".yt-dlp-atualizado"), "w") as f:
        f.write(time.ctime())   # acabou de instalar a versão mais nova: não precisa "atualizar" agora
    ok("bibliotecas de Python")
    return py


def atualiza_baixador(py):
    """O YouTube muda direto e o yt-dlp precisa acompanhar: atualiza sozinho uma vez por semana."""
    marca = os.path.join(FERR if PORTATIL else os.path.join(PASTA, ".venv"), ".yt-dlp-atualizado")
    try:
        if os.path.exists(marca) and time.time() - os.path.getmtime(marca) < 7 * 86400:
            return
        print("Conferindo se o baixador do YouTube tem atualização…")
        if subprocess.run([py, "-m", "pip", "install", "-q", *PIP, "--upgrade", "yt-dlp", "yt-dlp-ejs"],
                          capture_output=True, timeout=180).returncode == 0:
            with open(marca, "w") as f:
                f.write(time.ctime())
    except Exception:
        pass  # sem internet agora: tenta na próxima vez


# ------------------------------------------------------------------ Node (pra ponte do WhatsApp)
def versao_node(node):
    try:
        v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        return int(v.lstrip("v").split(".")[0])
    except Exception:
        return 0


def node_portatil():
    pastas = sorted(d for d in os.listdir(FERR) if d.startswith("node-")) if os.path.isdir(FERR) else []
    for d in reversed(pastas):
        n = os.path.join(FERR, d, "node.exe" if WIN else os.path.join("bin", "node"))
        if os.path.exists(n):
            return n
    return None


def contexto_ssl(py):
    """O Python do python.org no Mac vem sem certificados: usa os do certifi instalado no .venv."""
    try:
        cafile = subprocess.run([py, "-c", "import certifi; print(certifi.where())"], capture_output=True,
                                text=True).stdout.strip()
        if cafile:
            return ssl.create_default_context(cafile=cafile)
    except Exception:
        pass
    return ssl.create_default_context()


def baixa_node(py):
    titulo("Baixando o Node.js (só na primeira vez, ~30 MB, do site oficial nodejs.org)…")
    ctx = contexto_ssl(py)
    abre = lambda url: urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "FabricaStickerwpp"}),
                                              context=ctx, timeout=60)
    versoes = json.load(abre("https://nodejs.org/dist/index.json"))
    v = next(x["version"] for x in versoes if x["version"].startswith("v22.") and x.get("lts"))
    maq = platform.machine().lower()
    arq = "arm64" if maq in ("arm64", "aarch64") else "x64"
    so, ext = ("win", "zip") if WIN else ("darwin", "tar.gz") if MAC else ("linux", "tar.xz")
    nome = f"node-{v}-{so}-{arq}.{ext}"
    somas = abre(f"https://nodejs.org/dist/{v}/SHASUMS256.txt").read().decode()
    esperado = next(l.split()[0] for l in somas.splitlines() if l.endswith("  " + nome))
    os.makedirs(FERR, exist_ok=True)
    destino = os.path.join(FERR, nome)
    h = hashlib.sha256()
    with abre(f"https://nodejs.org/dist/{v}/{nome}") as r, open(destino, "wb") as f:
        total, feito, ultimo = int(r.headers.get("Content-Length") or 0), 0, -1
        while bloco := r.read(1 << 20):
            h.update(bloco)
            f.write(bloco)
            feito += len(bloco)
            if total:
                pct = feito * 100 // total
                if pct != ultimo:
                    ultimo = pct
                    print(f"\r  {'█' * (pct // 4)}{'░' * (25 - pct // 4)} {pct}%  ({feito // 1048576} de {total // 1048576} MB)", end="", flush=True)
        print()
    if h.hexdigest() != esperado:
        os.remove(destino)
        falha("O download do Node veio corrompido (a assinatura não bate). Tente de novo.")
    ok(f"Node {v} baixado e conferido (SHA-256)")
    if ext == "zip":
        with zipfile.ZipFile(destino) as z:
            z.extractall(FERR)
    else:
        with tarfile.open(destino) as t:
            if hasattr(tarfile, "data_filter"):
                t.extractall(FERR, filter="data")
            else:
                t.extractall(FERR)
    os.remove(destino)
    return node_portatil()


def acha_node(py):
    sistema = shutil.which("node") or (shutil.which("node", path="/opt/homebrew/bin:/usr/local/bin") if MAC else None)
    if sistema and versao_node(sistema) >= 20 and os.environ.get("FIG_NODE_PORTATIL") != "1":
        return sistema
    portatil = node_portatil()
    if portatil and versao_node(portatil) >= 20:
        return portatil
    if sistema:
        aviso(f"Seu Node é antigo (versão {versao_node(sistema)}); vou usar um Node próprio só pra este app.")
    elif os.environ.get("FIG_NODE_PORTATIL") != "1":
        aviso("Não achei o Node.js; vou baixar um só pra este app (não mexe no resto do computador).")
    try:
        return baixa_node(py)
    except SystemExit:
        raise
    except Exception as e:
        falha(f"Não consegui baixar o Node.js ({e}). Instale pelo site https://nodejs.org (versão LTS) e tente de novo.")


def npm_cli(node):
    real = os.path.dirname(os.path.realpath(node))
    for c in (os.path.join(real, "node_modules", "npm", "bin", "npm-cli.js"),
              os.path.join(real, "..", "lib", "node_modules", "npm", "bin", "npm-cli.js"),
              "/usr/share/nodejs/npm/bin/npm-cli.js", "/usr/lib/node_modules/npm/bin/npm-cli.js"):
        if os.path.exists(c):
            return [node, os.path.normpath(c)]
    npm = shutil.which("npm")
    if npm:
        return [npm]
    falha("Não achei o npm (vem junto com o Node.js). Instale o Node.js LTS pelo site https://nodejs.org.")


def prepara_zap(node):
    zap = os.path.join(PASTA, "zap")
    lock = open(os.path.join(zap, "package-lock.json"), "rb").read()
    marca = os.path.join(zap, "node_modules", ".instalado")
    assinatura = hashlib.sha256(lock + node.encode()).hexdigest()
    if os.path.exists(marca) and open(marca).read() == assinatura and "--reinstalar" not in ARGS:
        return
    titulo("Instalando a ponte do WhatsApp (só na primeira vez, ~25 MB, pode levar 1 ou 2 minutos)…")
    env = {**os.environ, "PATH": os.path.dirname(node) + os.pathsep + os.environ["PATH"]}
    if not roda(npm_cli(node) + ["ci", "--no-audit", "--no-fund", "--loglevel=error", "--fetch-retries=6", "--fetch-retry-maxtimeout=120000", "--fetch-timeout=600000"], cwd=zap, env=env):
        falha("A internet caiu ou ficou instável durante o download da ponte do WhatsApp.\n"
              "Feche esta janela e abra o app de novo: ele tenta outra vez (o que já baixou não baixa de novo).")
    with open(marca, "w") as f:
        f.write(assinatura)
    ok("ponte do WhatsApp")


# ------------------------------------------------------------------ abrir
def main():
    print(cor("1;32", "\n🟢 Fábrica de Figurinhas"))
    if sys.version_info < (3, 10):
        falha(f"Precisa de Python 3.10 ou mais novo (este é o {platform.python_version()}).")
    if porta_ocupada(PORTA) and "--so-instalar" not in ARGS:
        print("O app já está aberto. Abrindo o navegador…")
        webbrowser.open(f"http://localhost:{PORTA}")
        return
    py = prepara_python()
    atualiza_baixador(py)
    ffmpeg = confere_ffmpeg(py)
    ok("ffmpeg")
    node = acha_node(py)
    ok(f"Node.js {versao_node(node)}")
    prepara_zap(node)
    os.makedirs(os.path.join(PASTA, "figurinhas"), exist_ok=True)
    os.makedirs(os.path.join(PASTA, "trabalho"), exist_ok=True)
    if "--so-instalar" in ARGS:
        ok("Tudo instalado.")
        return

    env = {**os.environ, "FIGURINHA_SEGREDO": secrets.token_hex(24), "FIGURINHA_FECHA_JUNTO": "1",
           "PATH": os.path.dirname(node) + os.pathsep + os.environ["PATH"], "PYTHONIOENCODING": "utf-8",
           "FIGURINHA_FFMPEG": ffmpeg}
    if porta_ocupada(PORTA_ZAP):
        aviso(f"A porta {PORTA_ZAP} está ocupada (sobrou uma ponte antiga aberta?). "
              "A figurinha com som pode não funcionar: feche as outras janelas do app ou reinicie o computador.")
    ponte = subprocess.Popen([node, os.path.join(PASTA, "zap", "enviar.mjs")], stdin=subprocess.PIPE, env=env,
                             cwd=os.path.join(PASTA, "zap"))
    app = subprocess.Popen([py, os.path.join(PASTA, "server.py"), "--sem-abrir"], stdin=subprocess.PIPE, env=env,
                           cwd=PASTA)

    def encerra(*_):
        raise KeyboardInterrupt
    import signal
    for nome in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, nome):
            try:
                signal.signal(getattr(signal, nome), encerra)
            except (ValueError, OSError):
                pass
    for _ in range(100):
        if porta_ocupada(PORTA) or app.poll() is not None:
            break
        time.sleep(0.1)
    if app.poll() is not None:
        ponte.terminate()
        falha("O app não abriu (veja a mensagem acima).")
    print(cor("1;32", f"\n✅ Aberto em http://localhost:{PORTA}"))
    print("   Deixe esta janela aberta enquanto usa. Pra fechar o app: feche a janela ou aperte Ctrl+C.\n")
    if "--sem-navegador" not in ARGS:
        webbrowser.open(f"http://localhost:{PORTA}")
    try:
        app.wait()
    except KeyboardInterrupt:
        pass
    finally:
        for p in (app, ponte):
            if p.poll() is None:
                p.terminate()
        for p in (app, ponte):
            try:
                p.stdin.close()
            except Exception:
                pass
        print("\nApp fechado. Até mais!")


if __name__ == "__main__":
    main()
