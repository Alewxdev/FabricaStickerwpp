#!/bin/zsh
# Instala a Fábrica de Figurinhas. Rode uma vez (clique duas vezes ou: ./instalar.command).
# Não precisa de senha de administrador: tudo fica dentro desta pasta.
cd "$(dirname "$0")"
set -e

verde() { print -P "%F{green}$1%f"; }
erro()  { print -P "%F{red}$1%f"; }

echo "== Fábrica de Figurinhas: instalação =="

falta=()
command -v python3 >/dev/null || falta+=(python)
command -v ffmpeg  >/dev/null || falta+=(ffmpeg)
command -v node    >/dev/null || falta+=(node)

if (( ${#falta} )); then
  echo "Faltam programas: ${falta[*]}"
  if command -v brew >/dev/null; then
    read "r?Instalar com o Homebrew agora (brew install ${falta[*]})? [s/N] "
    if [[ $r == [sS]* ]]; then
      brew install "${falta[@]}"
    else
      erro "Instale e rode de novo."; exit 1
    fi
  else
    erro "Instale o Homebrew (https://brew.sh) e depois: brew install ${falta[*]}"
    exit 1
  fi
fi

python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { erro "Precisa de Python 3.10 ou mais novo (brew install python)."; exit 1; }
node -e 'process.exit(Number(process.versions.node.split(".")[0]) < 20 ? 1 : 0)' || { erro "Precisa de Node 20 ou mais novo (brew install node)."; exit 1; }
ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libopus || { erro "Seu ffmpeg não tem libopus (o som da figurinha). Use: brew install ffmpeg"; exit 1; }

echo "1/2 Python (Pillow + yt-dlp) na pasta .venv…"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

echo "2/2 Ponte do WhatsApp (zap/)…"
( cd zap && npm ci --no-audit --no-fund --loglevel=error )

chmod +x abrir.command
verde "Pronto! Agora abra pelo abrir.command (clique duas vezes)."
