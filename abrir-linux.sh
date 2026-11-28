#!/usr/bin/env bash
# Linux: abre a Fábrica de Figurinhas. No terminal, dentro da pasta:  ./abrir-linux.sh
# Na primeira vez ele baixa tudo sozinho (uns 2 a 5 minutos). Não precisa de sudo.
cd "$(dirname "$0")" || exit 1

pausa() { [ -t 0 ] && read -rp "Aperte Enter pra fechar…" _; }
if [ ! -f iniciar.py ]; then
  echo "Parece que você abriu de dentro do .zip. Extraia primeiro (botão direito → Extrair aqui)"
  echo "e rode o ./abrir-linux.sh de dentro da pasta extraída."
  pausa; exit 1
fi

PY=".ferramentas/python/bin/python3"
if [ ! -x "$PY" ]; then
  # Python portátil oficial (python-build-standalone, da Astral), conferido pelo SHA-256
  REL="20261110"; VER="3.12.16"
  case "$(uname -m)" in
    x86_64|amd64)  ARQ="x86_64-unknown-linux-gnu";  SHA="c2f87d4b4e8db3abddb0f116c6ccfc503d0cbdbb9ee8faacddad1b679ec12e99" ;;
    aarch64|arm64) ARQ="aarch64-unknown-linux-gnu"; SHA="4792f81750282597fb2a3389fe18b945ed2ba6aad5e45ad406d122c58cb33081" ;;
    *) echo "Processador $(uname -m) não suportado (só 64 bits: x86_64 ou ARM64)."; pausa; exit 1 ;;
  esac
  NOME="cpython-${VER}+${REL}-${ARQ}-install_only.tar.gz"
  URL="https://github.com/astral-sh/python-build-standalone/releases/download/${REL}/${NOME//+/%2B}"
  echo "Primeira vez: baixando o Python só pro app (~30 MB)…"
  mkdir -p .ferramentas
  if command -v curl >/dev/null; then
    curl -fL --retry 3 --progress-bar -o ".ferramentas/$NOME" "$URL"
  else
    wget -q --show-progress -O ".ferramentas/$NOME" "$URL"
  fi || { echo "Não consegui baixar. Confira a internet e rode de novo."; pausa; exit 1; }
  if [ "$(sha256sum ".ferramentas/$NOME" | cut -d' ' -f1)" != "$SHA" ]; then
    rm -f ".ferramentas/$NOME"
    echo "O download veio diferente do esperado (por segurança, parei). Tente de novo."; pausa; exit 1
  fi
  tar -xzf ".ferramentas/$NOME" -C .ferramentas && rm -f ".ferramentas/$NOME"
fi

exec "$PY" iniciar.py "$@"
