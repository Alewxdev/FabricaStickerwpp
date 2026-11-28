#!/bin/zsh
# Mac: clique duas vezes pra abrir a Fábrica de Figurinhas.
# Na primeira vez ele baixa tudo sozinho (uns 2 a 5 minutos). Não precisa instalar nada antes.
cd "$(dirname "$0")" || exit 1
if [[ ! -f iniciar.py ]]; then
  echo "Parece que você abriu de dentro do .zip. Descompacte primeiro (dois cliques no .zip)"
  echo "e abra o abrir-mac.command de dentro da pasta FabricaStickerwpp-main."
  [[ -t 0 ]] && read -k1 "?Aperte qualquer tecla pra fechar…"; exit 1
fi

PY=".ferramentas/python/bin/python3"
if [[ ! -x $PY ]]; then
  # Python portátil oficial (python-build-standalone, da Astral), conferido pelo SHA-256
  REL="20261110"; VER="3.12.16"
  if [[ "$(uname -m)" == "arm64" ]]; then
    ARQ="aarch64-apple-darwin"; SHA="e956e60bc9465d577ef8062059aa05cd3a2665b4b8678a2ed24e432368330b8f"
  else
    ARQ="x86_64-apple-darwin";  SHA="83f2922437e6d546d0fcdb8c11f150a8e52787e8d9ea8651b1974e20908eb1bc"
  fi
  NOME="cpython-${VER}+${REL}-${ARQ}-install_only.tar.gz"
  echo "Primeira vez: baixando o Python só pro app (~20 MB)…"
  mkdir -p .ferramentas
  if ! curl -fL --retry 3 --progress-bar -o ".ferramentas/$NOME" \
      "https://github.com/astral-sh/python-build-standalone/releases/download/${REL}/${NOME//+/%2B}"; then
    echo "Não consegui baixar. Confira a internet e abra de novo."; read -k1 "?Aperte uma tecla…"; exit 1
  fi
  if [[ "$(shasum -a 256 ".ferramentas/$NOME" | cut -d' ' -f1)" != "$SHA" ]]; then
    rm -f ".ferramentas/$NOME"
    echo "O download veio diferente do esperado (por segurança, parei). Tente de novo."; read -k1 "?Aperte uma tecla…"; exit 1
  fi
  tar -xzf ".ferramentas/$NOME" -C .ferramentas && rm -f ".ferramentas/$NOME"
fi

exec "$PY" iniciar.py "$@"
