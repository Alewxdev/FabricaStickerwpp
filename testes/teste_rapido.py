#!/usr/bin/env python3
"""Teste rápido: confere se a Fábrica de Figurinhas funciona neste computador.

Rode:  .venv/bin/python testes/teste_rapido.py
Não mexe nas suas figurinhas (usa uma pasta temporária) e não fala com o WhatsApp.
"""
import http.client, json, os, shutil, subprocess, sys, tempfile, threading

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import server  # noqa: E402

ok_total = 0


def confere(cond, msg):
    global ok_total
    if not cond:
        print("  ✗", msg)
        sys.exit(1)
    ok_total += 1
    print("  ✓", msg)


def animada(caminho):
    with open(caminho, "rb") as f:
        cab = f.read(64)
    return cab[:4] == b"RIFF" and cab[8:12] == b"WEBP" and b"ANIM" in open(caminho, "rb").read(200)


tmp = tempfile.mkdtemp(prefix="teste-figurinha-")
server.TRAB = os.path.join(tmp, "trabalho")
server.SAIDA = os.path.join(tmp, "figurinhas")
os.makedirs(server.TRAB)
os.makedirs(server.SAIDA)
ff = [server.FFMPEG, "-v", "error", "-y"]

try:
    print("1) Vídeo → figurinha")
    vid = "a" * 32 + ".mp4"
    subprocess.run(ff + ["-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=5", "-f", "lavfi", "-i", "sine=f=440:d=5",
                         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                         os.path.join(server.TRAB, vid)], check=True)
    r = server.fazer({"id": vid, "inicio": 1, "fim": 4, "modo": "cortar", "cx": 0.2, "cy": 0, "cs": 1,
                      "texto": "TESTE", "posTexto": "baixo", "velocidade": 1})
    webp = os.path.join(server.SAIDA, r["zap"]["webp"])
    confere(animada(webp), "figurinha .webp animada")
    confere(r["cabe"] and os.path.getsize(webp) <= 500_000, f"até 500 KB ({r['kbWebp']} KB)")
    confere(r["zap"]["ogg"] and os.path.getsize(os.path.join(server.SAIDA, r["zap"]["ogg"])) > 0, "som .ogg (Opus)")
    confere(os.path.getsize(os.path.join(server.SAIDA, os.path.basename(r["mp4"]))) > 0, "vídeo .mp4 com som")

    print("2) Foto + áudio → figurinha")
    foto_orig = os.path.join(server.TRAB, "b" * 32 + ".jpg")
    som_orig = os.path.join(server.TRAB, "c" * 32 + ".m4a")
    subprocess.run(ff + ["-f", "lavfi", "-i", "testsrc=s=900x600", "-frames:v", "1", foto_orig], check=True)
    subprocess.run(ff + ["-f", "lavfi", "-i", "sine=f=660:d=6", "-c:a", "aac", som_orig], check=True)
    foto = server.recebe_foto(foto_orig)
    confere(foto["w"] == 900 and foto["h"] == 600, "foto lida")
    audio = server.recebe_audio(som_orig)
    confere(5.5 < audio["dur"] < 6.5 and len(audio["onda"]) > 100, "áudio lido (onda + duração)")
    for efeito in ("parada", "pulsando", "tremendo", "balancando"):
        r = server.fazer_foto({"foto": foto["id"], "audio": audio["id"], "inicio": 1, "fim": 4, "modo": "cortar",
                               "cx": 0, "cy": 0, "cs": 1, "texto": "OI", "efeito": efeito})
        webp = os.path.join(server.SAIDA, r["zap"]["webp"])
        confere(animada(webp) and r["cabe"] and r["zap"]["ogg"], f"efeito {efeito} ({r['kbWebp']} KB)")

    print("3) Segurança do servidor local")
    server.PORTA = 18799
    srv = server.ThreadingHTTPServer(("127.0.0.1", server.PORTA), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def pede(metodo, caminho, host, origem=None, corpo=None):
        c = http.client.HTTPConnection("127.0.0.1", server.PORTA, timeout=10)
        h = {"Host": host}
        if origem:
            h["Origin"] = origem
        c.request(metodo, caminho, body=corpo, headers=h)
        resp = c.getresponse()
        resp.read()
        return resp.status

    confere(pede("GET", "/", f"localhost:{server.PORTA}") == 200, "página abre em localhost")
    confere(pede("GET", "/", f"site-malicioso.com:{server.PORTA}") == 403, "bloqueia outro site (DNS rebinding)")
    confere(pede("GET", "/zap/estado", f"site-malicioso.com:{server.PORTA}") == 403, "QR do WhatsApp protegido")
    confere(pede("POST", "/fazer", f"localhost:{server.PORTA}", "https://site-malicioso.com", "{}") == 403,
            "bloqueia pedido de outro site (CSRF)")
    confere(pede("GET", "/saida/..%2f..%2fserver.py", f"localhost:{server.PORTA}") == 404, "não deixa ler arquivos fora da pasta")
    srv.shutdown()

    print("4) Ponte do WhatsApp (sem conectar)")
    zap = os.path.join(os.path.dirname(AQUI), "zap")
    import glob
    ferr = os.path.join(os.path.dirname(AQUI), ".ferramentas")
    node = next(iter(glob.glob(os.path.join(ferr, "node-*", "bin", "node")) + glob.glob(os.path.join(ferr, "node-*", "node.exe"))),
                None) or shutil.which("node")
    teste_js = ("const m = await import('./figurinha-som.mjs'); "
                "if (typeof m.enviaFigurinhaComSom !== 'function') process.exit(1);")
    r = subprocess.run([node, "--input-type=module", "-e", teste_js], cwd=zap, capture_output=True, text=True)
    confere(r.returncode == 0, "bibliotecas do WhatsApp carregam" + ("" if r.returncode == 0 else ": " + r.stderr[-300:]))
    r = subprocess.run([node, "enviar.mjs"], cwd=zap, capture_output=True, text=True, timeout=20,
                       env={**os.environ, "FIGURINHA_SEGREDO": ""})
    confere(r.returncode != 0, "ponte se recusa a rodar sem a senha do app")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n✅ Tudo certo ({ok_total} verificações).")
