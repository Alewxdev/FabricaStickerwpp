#!/usr/bin/env python3
"""Teste "antivírus chato": usa a página por um intermediário que corta conexões.

Simula o que alguns antivírus (ex.: McAfee) fazem no Windows: derrubam conexões, até em
localhost (WinError 10053). O intermediário fica entre o navegador e o app e:
  - corta qualquer conexão que dure mais de 1,5 s;
  - derruba 10% das conexões antes de chegarem no app;
  - joga fora a resposta de mais 8% (o app trabalhou, mas o navegador não recebe nada).
Mesmo assim o navegador tem que conseguir fazer as figurinhas.

Precisa do Playwright (veja teste_navegador.py). Portas de teste: 18790 (app), 18796 (intermediário).
"""
import asyncio, os, random, shutil, socket, subprocess, sys, tempfile, threading, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP, PX, PORTA_ZAP = 18790, 18796, 18791
sys.path.insert(0, RAIZ)
import server as srv_mod  # só pra achar o ffmpeg do app
from playwright.sync_api import sync_playwright

cortes = {"tempo": 0, "antes": 0, "resposta": 0, "total": 0}


def ocupada(p):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", p)) == 0


async def atende(cr, cw, rnd):
    cortes["total"] += 1
    sw = None
    try:
        cab = await asyncio.wait_for(cr.readuntil(b"\r\n\r\n"), 5)
        cab = cab.replace(f":{PX}".encode(), f":{APP}".encode())
        sorte = rnd.random()
        if sorte < 0.10:
            cortes["antes"] += 1
            return
        sr, sw = await asyncio.open_connection("127.0.0.1", APP)
        sw.write(cab)

        async def ida():
            while dado := await cr.read(65536):
                sw.write(dado)
                await sw.drain()

        async def volta():
            joga_fora = sorte < 0.18
            while dado := await sr.read(65536):
                if not joga_fora:
                    cw.write(dado)
                    await cw.drain()
            if joga_fora:
                cortes["resposta"] += 1
                raise ConnectionAbortedError

        t_ida = asyncio.ensure_future(ida())
        try:
            await asyncio.wait_for(volta(), 1.5)
            cw.close()
            return
        except asyncio.TimeoutError:
            cortes["tempo"] += 1
        finally:
            t_ida.cancel()
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError, asyncio.TimeoutError):
        pass
    finally:
        for w in (cw, sw):
            if w is not None:
                try:
                    w.transport.abort()   # "RST": igual ao corte do antivírus
                except Exception:
                    pass


def roda_intermediario(pronto):
    rnd = random.Random(7)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    srv = loop.run_until_complete(asyncio.start_server(lambda r, w: atende(r, w, rnd), "127.0.0.1", PX))
    pronto.set()
    loop.run_forever()


tmp = tempfile.mkdtemp(prefix="teste-corte-")
video, foto, som = (os.path.join(tmp, n) for n in ("celular.mp4", "foto.png", "risada.m4a"))
ff = [srv_mod.FFMPEG, "-nostdin", "-v", "error", "-y"]
subprocess.run(ff + ["-f", "lavfi", "-i", "mandelbrot=s=1080x1920:r=30,noise=alls=25:allf=t", "-f", "lavfi", "-i", "sine=f=300:d=8",
                     "-t", "8", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", video],
               check=True, stdin=subprocess.DEVNULL)
subprocess.run(ff + ["-f", "lavfi", "-i", "testsrc=s=1200x900", "-frames:v", "1", foto], check=True, stdin=subprocess.DEVNULL)
subprocess.run(ff + ["-f", "lavfi", "-i", "sine=f=660:d=4", "-c:a", "aac", som], check=True, stdin=subprocess.DEVNULL)

pronto = threading.Event()
threading.Thread(target=roda_intermediario, args=(pronto,), daemon=True).start()
pronto.wait(10)

env = {**os.environ, "FIGURINHA_PORTA": str(APP), "FIGURINHA_PORTA_ZAP": str(PORTA_ZAP), "PYTHONIOENCODING": "utf-8"}
app = subprocess.Popen([sys.executable, os.path.join(RAIZ, "iniciar.py"), "--sem-navegador", "--sim"], cwd=RAIZ, env=env,
                       stdin=subprocess.DEVNULL)
LIMITE = int(os.environ.get("FIG_LIMITE", "240")) * 1000
try:
    for _ in range(600):
        if ocupada(APP) or app.poll() is not None:
            break
        time.sleep(0.5)
    assert app.poll() is None, "o iniciar.py fechou sozinho"
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        for tentativa in range(10):   # a própria página também pode ser cortada: recarrega (como a pessoa faria)
            try:
                pag.goto(f"http://localhost:{PX}/", timeout=10_000)
                pag.wait_for_selector("#fazer", timeout=5_000)
                break
            except Exception:
                time.sleep(0.5)
        t0 = time.time()
        pag.set_input_files("#arquivo", video)
        pag.wait_for_selector("#palco-wrap", state="visible", timeout=LIMITE)
        pag.wait_for_function("!document.querySelector('#fazer').disabled", timeout=60_000)
        pag.click("#fazer")
        pag.wait_for_function("/Pronto|Deu ruim/.test(document.querySelector('#status').textContent)", timeout=LIMITE)
        st = pag.inner_text("#status")
        assert "Pronto" in st, f"vídeo: {st!r}"
        print(f"  ✓ figurinha de vídeo mesmo com conexões cortadas ({time.time() - t0:.1f}s)", flush=True)

        t0 = time.time()
        pag.click('#tipo button[data-v="foto"]')
        pag.set_input_files("#arquivo", foto)
        pag.wait_for_selector("#palco-wrap", state="visible", timeout=LIMITE)
        pag.set_input_files("#arquivoAudio", som)
        pag.wait_for_selector("#audioEditor", state="visible", timeout=LIMITE)
        pag.wait_for_function("document.querySelector('#fazer').textContent.trim() === 'Fazer figurinha'", timeout=LIMITE)
        pag.click("#fazer")
        pag.wait_for_function("/Pronto|Deu ruim/.test(document.querySelector('#status').textContent)", timeout=LIMITE)
        st = pag.inner_text("#status")
        assert "Pronto" in st, f"foto: {st!r}"
        print(f"  ✓ figurinha de foto + áudio mesmo com conexões cortadas ({time.time() - t0:.1f}s)", flush=True)
        nav.close()
    print(f"  (o intermediário cortou {cortes['tempo']} por tempo, {cortes['antes']} antes de chegar e "
          f"{cortes['resposta']} respostas, de {cortes['total']} conexões)")
finally:
    app.terminate()
    try:
        app.wait(15)
    except subprocess.TimeoutExpired:
        app.kill()
    shutil.rmtree(tmp, ignore_errors=True)
print("\n✅ Aguenta conexões cortadas (antivírus chato).")
