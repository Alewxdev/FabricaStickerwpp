#!/bin/zsh
# Clique duas vezes pra abrir a Fábrica de Figurinhas.
cd "$(dirname "$0")"
if lsof -iTCP:8790 -sTCP:LISTEN >/dev/null 2>&1; then
  open http://localhost:8790
  exit 0
fi

if [ ! -x .venv/bin/python ]; then
  echo "Primeira vez? Instalando antes…"
  ./instalar.command || exit 1
fi

# segredo novo a cada vez: só o app consegue falar com a ponte do WhatsApp
export FIGURINHA_SEGREDO=$(openssl rand -hex 24)

if [ -d zap/node_modules/@whiskeysockets/baileys ]; then
  pkill -f "$PWD/zap/enviar.mjs" 2>/dev/null
  node "$PWD/zap/enviar.mjs" &
  ZAP=$!
  trap 'kill $ZAP 2>/dev/null' EXIT INT TERM
else
  echo "(Figurinha com som desligada: rode o instalar.command)"
fi

.venv/bin/python server.py
