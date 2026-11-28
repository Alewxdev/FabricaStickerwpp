#!/usr/bin/env python3
"""Teste de ponta a ponta: abre o app pelo iniciar.py, confere a página e a ponte do WhatsApp, e fecha.

Usa portas de teste (18790/18791), então pode rodar com o app de verdade aberto.
"""
import json, os, socket, subprocess, sys, time, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA, PORTA_ZAP = 18790, 18791


def ocupada(p):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", p)) == 0


def pega(caminho):
    with urllib.request.urlopen(f"http://localhost:{PORTA}{caminho}", timeout=10) as r:
        return r.status, r.read()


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
finally:
    app.terminate()
    try:
        app.wait(15)
    except subprocess.TimeoutExpired:
        app.kill()

for _ in range(40):
    if not ocupada(PORTA) and not ocupada(PORTA_ZAP):
        break
    time.sleep(0.5)
assert not ocupada(PORTA) and not ocupada(PORTA_ZAP), "sobrou processo aberto depois de fechar"
print("  ✓ fechou tudo ao sair")
print("\n✅ App abre e fecha direitinho.")
