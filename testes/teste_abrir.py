#!/usr/bin/env python3
"""Teste de ponta a ponta: abre o app pelo iniciar.py, confere a página e a ponte do WhatsApp, e fecha.

Usa portas de teste (18790/18791), então pode rodar com o app de verdade aberto.
"""
import json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA, PORTA_ZAP = 18790, 18791


def ocupada(p):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", p)) == 0


def pega(caminho):
    with urllib.request.urlopen(f"http://localhost:{PORTA}{caminho}", timeout=10) as r:
        return r.status, r.read()


GERADOS = []
env = {**os.environ, "FIGURINHA_PORTA": str(PORTA), "FIGURINHA_PORTA_ZAP": str(PORTA_ZAP), "PYTHONIOENCODING": "utf-8"}
app = subprocess.Popen([sys.executable, os.path.join(RAIZ, "iniciar.py"), "--sem-navegador", "--sim"],
                       cwd=RAIZ, env=env, stdin=subprocess.DEVNULL)
try:
    for _ in range(600):  # até 5 min (na primeira vez ainda instala)
        if ocupada(PORTA) or app.poll() is not None:
            break
        time.sleep(0.5)
    assert app.poll() is None, "o iniciar.py fechou sozinho"
    st, corpo = pega("/")
    assert st == 200 and b"Figurinhas" in corpo, "página não abriu"
    print("  ✓ página abriu")
    estado = None
    for _ in range(60):
        estado = json.loads(pega("/zap/estado")[1]).get("estado")
        if estado in ("qr", "conectando", "conectado"):
            break
        time.sleep(1)
    assert estado in ("qr", "conectando", "conectado"), f"ponte do WhatsApp não respondeu (estado={estado})"
    print(f"  ✓ ponte do WhatsApp rodando (estado: {estado})")

    # faz figurinhas pela página, como o usuário (o app foi aberto pelo iniciar.py)
    sys.path.insert(0, RAIZ)
    import server as srv_mod  # só pra achar o ffmpeg do app
    tmp = tempfile.mkdtemp(prefix="teste-abrir-")
    video, foto, som = (os.path.join(tmp, n) for n in ("v.mp4", "f.png", "s.m4a"))
    ff = [srv_mod.FFMPEG, "-nostdin", "-v", "error", "-y"]
    subprocess.run(ff + ["-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=4", "-f", "lavfi", "-i", "sine=f=440:d=4",
                         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", video], check=True, stdin=subprocess.DEVNULL)
    subprocess.run(ff + ["-f", "lavfi", "-i", "testsrc=s=800x600", "-frames:v", "1", foto], check=True, stdin=subprocess.DEVNULL)
    subprocess.run(ff + ["-f", "lavfi", "-i", "sine=f=660:d=3", "-c:a", "aac", som], check=True, stdin=subprocess.DEVNULL)
    ORIG = {"Origin": f"http://localhost:{PORTA}"}

    def posta(caminho, corpo, tipo="application/octet-stream", timeout=240):
        req = urllib.request.Request(f"http://localhost:{PORTA}{caminho}", data=corpo, method="POST",
                                     headers={**ORIG, "Content-Type": tipo})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())

    t0 = time.time()
    d = posta("/enviar?ext=mp4", open(video, "rb").read())
    r = posta("/fazer", json.dumps({"id": d["id"], "inicio": 0.5, "fim": 3, "modo": "cortar", "cx": 0.2, "cy": 0, "cs": 1,
                                     "texto": "OI", "posTexto": "baixo", "velocidade": 1}).encode(), "application/json")
    assert r.get("cabe") and r["zap"]["ogg"], f"figurinha de vídeo falhou: {r}"
    GERADOS += [r["zap"]["webp"], r["zap"]["ogg"], os.path.basename(r["mp4"])]
    print(f"  ✓ figurinha de vídeo feita pela página ({time.time() - t0:.1f}s)")
    t0 = time.time()
    fo = posta("/enviarFoto?ext=png", open(foto, "rb").read())
    au = posta("/enviarAudio?ext=m4a", open(som, "rb").read())
    r = posta("/fazerFoto", json.dumps({"foto": fo["id"], "audio": au["id"], "inicio": 0, "fim": 2.5, "modo": "cortar",
                                         "cx": 0, "cy": 0, "cs": 1, "texto": "KKK", "efeito": "pulsando"}).encode(), "application/json")
    assert r.get("cabe") and r["zap"]["ogg"], f"figurinha de foto falhou: {r}"
    GERADOS += [r["zap"]["webp"], r["zap"]["ogg"], os.path.basename(r["mp4"])]
    print(f"  ✓ figurinha de foto + áudio feita pela página ({time.time() - t0:.1f}s)")
    shutil.rmtree(tmp, ignore_errors=True)
finally:
    app.terminate()
    try:
        app.wait(15)
    except subprocess.TimeoutExpired:
        app.kill()

for nome in set(GERADOS):
    try:
        os.remove(os.path.join(RAIZ, "figurinhas", nome))
    except OSError:
        pass

for _ in range(40):
    if not ocupada(PORTA) and not ocupada(PORTA_ZAP):
        break
    time.sleep(0.5)
assert not ocupada(PORTA) and not ocupada(PORTA_ZAP), "sobrou processo aberto depois de fechar"
print("  ✓ fechou tudo ao sair")
print("\n✅ App abre e fecha direitinho.")
