#!/usr/bin/env python3
"""Teste com navegador de verdade: abre o app pelo iniciar.py e usa a página como uma pessoa.

Escolhe um vídeo pesado (1080x1920, como de celular), clica em "Fazer figurinha" e espera o
"Pronto"; depois faz o mesmo com foto + áudio. Roda no GitHub Actions (Windows, Mac e Linux).

Precisa do Playwright:  python -m pip install playwright && python -m playwright install chromium
Usa portas de teste (18790/18791), então pode rodar com o app de verdade aberto.
"""
import os, shutil, socket, subprocess, sys, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA, PORTA_ZAP = 18790, 18791
sys.path.insert(0, RAIZ)
import server as srv_mod  # só pra achar o ffmpeg do app
from playwright.sync_api import sync_playwright


def ocupada(p):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", p)) == 0


tmp = tempfile.mkdtemp(prefix="teste-nav-")
video, foto, som = (os.path.join(tmp, n) for n in ("celular.mp4", "foto.png", "risada.m4a"))
ff = [srv_mod.FFMPEG, "-nostdin", "-v", "error", "-y"]
print("Gerando arquivos de teste (vídeo pesado de celular)…", flush=True)
subprocess.run(ff + ["-f", "lavfi", "-i", "mandelbrot=s=1080x1920:r=30,noise=alls=25:allf=t", "-f", "lavfi", "-i", "sine=f=300:d=8",
                     "-t", "8", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", video],
               check=True, stdin=subprocess.DEVNULL)
subprocess.run(ff + ["-f", "lavfi", "-i", "testsrc=s=1200x900", "-frames:v", "1", foto], check=True, stdin=subprocess.DEVNULL)
subprocess.run(ff + ["-f", "lavfi", "-i", "sine=f=660:d=4", "-c:a", "aac", som], check=True, stdin=subprocess.DEVNULL)

env = {**os.environ, "FIGURINHA_PORTA": str(PORTA), "FIGURINHA_PORTA_ZAP": str(PORTA_ZAP), "PYTHONIOENCODING": "utf-8"}
app = subprocess.Popen([sys.executable, os.path.join(RAIZ, "iniciar.py"), "--sem-navegador", "--sim"], cwd=RAIZ, env=env,
                       stdin=subprocess.DEVNULL)
gerados = []
erros_js = []
try:
    for _ in range(600):
        if ocupada(PORTA) or app.poll() is not None:
            break
        time.sleep(0.5)
    assert app.poll() is None, "o iniciar.py fechou sozinho"

    with sync_playwright() as pw:
        # microfone falso (o Chromium gera um som de teste), sem pedir permissão
        nav = pw.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        ctx = nav.new_context(viewport={"width": 1366, "height": 768}, permissions=["microphone"])
        pag = ctx.new_page()
        pag.on("pageerror", lambda e: erros_js.append(str(e)))
        pag.goto(f"http://localhost:{PORTA}/")
        print("  ✓ página abriu no navegador", flush=True)

        # 1) vídeo
        t0 = time.time()
        pag.set_input_files("#arquivo", video)
        pag.wait_for_selector("#palco-wrap", state="visible", timeout=120_000)
        pag.wait_for_function("!document.querySelector('#fazer').disabled", timeout=60_000)
        pag.click("#fazer")
        pag.wait_for_selector("#resultado", state="visible", timeout=240_000)
        st = pag.inner_text("#status")
        assert "Pronto" in st, f"vídeo: status inesperado: {st!r}"
        info = pag.inner_text("#rWebpInfo")
        gerados += [pag.get_attribute("#rWebp", "src"), pag.get_attribute("#rMp4", "src")]
        print(f"  ✓ figurinha de vídeo pela página ({time.time() - t0:.1f}s · {info})", flush=True)

        # 2) foto + áudio
        t0 = time.time()
        pag.click('#tipo button[data-v="foto"]')
        pag.set_input_files("#arquivo", foto)
        pag.wait_for_selector("#palco-wrap", state="visible", timeout=60_000)
        pag.set_input_files("#arquivoAudio", som)
        pag.wait_for_selector("#audioEditor", state="visible", timeout=60_000)
        pag.wait_for_function("document.querySelector('#fazer').textContent.trim() === 'Fazer figurinha'", timeout=60_000)
        pag.click('#efeito button[data-v="pulsando"]')
        pag.fill("#texto", "KKKKKK")
        pag.click("#fazer")
        pag.wait_for_function("document.querySelector('#status').textContent.includes('Pronto')", timeout=240_000)
        info = pag.inner_text("#rWebpInfo")
        gerados += [pag.get_attribute("#rWebp", "src"), pag.get_attribute("#rMp4", "src")]
        assert "som de" in info, f"foto: figurinha sem som? {info!r}"
        print(f"  ✓ figurinha de foto + áudio pela página ({time.time() - t0:.1f}s · {info})", flush=True)
        # 3) gravando o áudio pelo microfone
        t0 = time.time()
        pag.click("#regravar")
        pag.wait_for_function("document.querySelector('#gravar').classList.contains('gravando')", timeout=20_000)
        time.sleep(2.2)
        pag.click("#gravar")
        pag.wait_for_function("/gravação\\.\\w+ · /.test(document.querySelector('#audioNome').textContent)", timeout=120_000)
        pag.wait_for_function("document.querySelector('#fazer').textContent.trim() === 'Fazer figurinha'", timeout=60_000)
        pag.click("#fazer")
        pag.wait_for_function("/Pronto|Deu ruim/.test(document.querySelector('#status').textContent)", timeout=240_000)
        st = pag.inner_text("#status")
        assert "Pronto" in st, f"gravação: {st!r}"
        info = pag.inner_text("#rWebpInfo")
        assert "som de" in info, f"gravação: figurinha sem som? {info!r}"
        import re
        assert re.search(r"som de [1-3](,\d)? s", info), f"gravação: usou o áudio errado (gravei ~2 s): {info!r}"
        print(f"  ✓ figurinha com áudio gravado no microfone ({time.time() - t0:.1f}s · {info})", flush=True)
        nav.close()
    assert not erros_js, f"erros de JavaScript na página: {erros_js}"
    print("  ✓ nenhum erro de JavaScript na página")
finally:
    app.terminate()
    try:
        app.wait(15)
    except subprocess.TimeoutExpired:
        app.kill()
    shutil.rmtree(tmp, ignore_errors=True)
    for g in gerados:
        if g:
            nome = os.path.basename(g.split("?")[0])
            for ext in ("", ):
                try:
                    os.remove(os.path.join(RAIZ, "figurinhas", nome))
                except OSError:
                    pass
print("\n✅ Funciona pelo navegador, do jeito que a pessoa usa.")
