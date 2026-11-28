# 🟢 Fábrica de Figurinhas (FabricaStickerwpp)

**Faça figurinhas animadas do WhatsApp, COM SOM, no seu computador.** Use um vídeo seu, um link do YouTube ou uma foto + um áudio (pode gravar na hora). Depois é um clique pra ela chegar no seu WhatsApp.

Funciona no **Windows**, no **Mac** e no **Linux**. Você **não precisa instalar nada antes**: na primeira vez, o próprio app baixa o que precisa.

[![Teste (Windows, Mac e Linux)](https://github.com/Alewxdev/FabricaStickerwpp/actions/workflows/teste.yml/badge.svg)](https://github.com/Alewxdev/FabricaStickerwpp/actions/workflows/teste.yml)

<p align="center"><img src="docs/img/03-video.png" alt="Tela do app fazendo uma figurinha de um vídeo" width="800"></p>

## 📥 Baixar

### 👉 [Clique aqui pra baixar (arquivo .zip)](https://github.com/Alewxdev/FabricaStickerwpp/archive/refs/heads/main.zip)

Depois siga o passo a passo do seu sistema:

- [🪟 Windows](#-windows)
- [🍎 Mac](#-mac)
- [🐧 Linux](#-linux)

Você precisa de internet na primeira vez (o app baixa uns 100 MB) e de um celular com WhatsApp.

---

### 🪟 Windows

1. Abra a pasta **Downloads** e clique com o **botão direito** no arquivo `FabricaStickerwpp-main.zip` → **Extrair tudo…** → **Extrair**.
   > ⚠️ Extraia mesmo. Se abrir direto de dentro do .zip, não funciona.
2. Entre na pasta extraída e dê **dois cliques** em **`abrir-windows.bat`**.
3. Se aparecer **"O Windows protegeu o computador"**, clique em **Mais informações** → **Executar assim mesmo**. Isso aparece com qualquer programa baixado que não é de uma grande empresa.
4. Vai abrir uma **janela preta**. Na primeira vez ela baixa e instala tudo sozinha (de 2 a 5 minutos). Depois o navegador abre com o app.

### 🍎 Mac

1. Abra a pasta **Downloads**. O Mac costuma descompactar sozinho. Se não, dê dois cliques no `.zip`.
2. Entre na pasta `FabricaStickerwpp-main` e dê **dois cliques** em **`abrir-mac.command`**.
3. Se o Mac disser que **não pode abrir porque é de um desenvolvedor não identificado**:
   - clique com o **botão direito** no `abrir-mac.command` → **Abrir** → **Abrir**; **ou**
   - vá em  → **Ajustes do Sistema** → **Privacidade e Segurança**, role até embaixo e clique em **Abrir Mesmo Assim**.
4. Vai abrir o **Terminal** (uma janela com texto). Na primeira vez ele baixa e instala tudo sozinho (de 2 a 5 minutos). Depois o navegador abre com o app.

### 🐧 Linux

1. Extraia o `.zip` (botão direito → **Extrair aqui**).
2. Abra o **Terminal** dentro da pasta extraída (botão direito dentro da pasta → **Abrir no terminal**) e rode:
   ```sh
   ./abrir-linux.sh
   ```
3. Na primeira vez ele baixa e instala tudo sozinho (de 2 a 5 minutos). Não precisa de `sudo`. Depois o navegador abre com o app.

> Funciona nas distribuições comuns de 64 bits (Ubuntu, Mint, Debian, Fedora, Arch, Pop!_OS…), em PCs normais (x86_64) ou ARM64.

---

## 🖥️ A primeira vez

A janela preta (Terminal) mostra o que está sendo instalado. Quando aparecer **✅ Aberto**, o navegador abre sozinho no app.

<p align="center"><img src="docs/img/00-primeira-vez.png" alt="Janela de instalação na primeira vez" width="720"></p>

> **Deixe essa janela aberta enquanto usa o app.** Pra fechar o app, é só fechar essa janela.
> Nas próximas vezes, o app abre em poucos segundos.

Se o navegador não abrir sozinho, abra você mesmo o endereço **http://localhost:8790**.

## 📱 Conectar seu WhatsApp (uma vez só)

Pra mandar as figurinhas pro seu celular, clique em **Conectar WhatsApp**. Vai aparecer um QR, igual ao do WhatsApp Web:

<p align="center"><img src="docs/img/02-conectar-whatsapp.png" alt="Janela com o QR pra conectar o WhatsApp" width="800"></p>

No celular: **WhatsApp → ⋮ (Android) ou Configurações (iPhone) → Aparelhos conectados → Conectar um aparelho** e aponte a câmera pro QR. Pronto: fica conectado nas próximas vezes também.

## 🎬 Fazer uma figurinha de um VÍDEO

1. Na aba **🎬 Vídeo**, **arraste um vídeo** pra área tracejada (ou clique nela pra escolher). Também dá pra **colar um link do YouTube** e clicar em **Baixar**.
2. **Arraste o quadrado verde** pra escolher a parte da imagem que vai aparecer. A bolinha do canto aumenta ou diminui o quadrado. Se preferir a imagem toda, clique em **Vídeo inteiro**.
3. Escreva um **texto** se quiser (ex.: `KKKKKK`).

<p align="center"><img src="docs/img/04-trecho.png" alt="Escolhendo o trecho do vídeo" width="800"></p>

4. Escolha o **trecho** (até 10 segundos): clique na cena que você quer na barra de cima e ajuste o começo e o fim puxando as barrinhas verdes na barra de baixo. **▶ Tocar trecho** mostra como vai ficar.
5. Clique em **Fazer figurinha**.

## 🖼️ Fazer uma figurinha de FOTO + ÁUDIO

1. Clique na aba **🖼 Foto + áudio** e arraste uma **foto** (jpg, png ou a foto HEIC do iPhone).
2. Em **2 · Áudio**, clique em **🎵 Escolher áudio** (mp3, áudio do WhatsApp, até o som de um vídeo) **ou** em **🎙 Gravar agora** pra gravar pelo microfone.

<p align="center"><img src="docs/img/06-foto-audio.png" alt="Foto escolhida com texto" width="800"></p>

3. Escolha o pedaço do som (até 10 segundos) arrastando a parte verde na onda. **▶ Ouvir trecho** deixa você escutar antes.
4. Escolha um **Movimento** (Parada, Pulsando, Tremendo ou Balançando). A prévia já mostra como fica.

<p align="center"><img src="docs/img/07-audio.png" alt="Escolhendo o trecho do áudio" width="800"></p>

5. Clique em **Fazer figurinha**.

## 🔊 Mandar pro WhatsApp

Clique em **🔊 Mandar COM SOM pro meu WhatsApp**:

<p align="center"><img src="docs/img/05-pronto-enviar.png" alt="Figurinha pronta e enviada" width="800"></p>

No celular, abra a conversa **com você mesmo** (aparece com o seu nome, "Você" ou "Eu"). Toque na figurinha → **Adicionar aos favoritos**. Pronto: ela fica nas suas figurinhas e você manda pra quem quiser, **com som**. 🎉

Também dá pra baixar o arquivo `.webp` (a figurinha sem som) e o `.mp4` (o vídeo com som). Tudo que você faz fica salvo na pasta **`figurinhas`**, dentro da pasta do app.

---

## ❓ Deu problema?

| O que aconteceu | O que fazer |
|---|---|
| Windows: "O Windows protegeu o computador" | **Mais informações** → **Executar assim mesmo**. |
| Windows: a janela abre e fecha na hora | Você extraiu o .zip? Clique com o botão direito → **Extrair tudo**, e abra o `abrir-windows.bat` da pasta extraída. |
| Mac: "não é possível abrir… desenvolvedor não identificado" | Botão direito no `abrir-mac.command` → **Abrir**, ou **Ajustes → Privacidade e Segurança → Abrir Mesmo Assim**. |
| Linux: "Permissão negada" | Rode `bash abrir-linux.sh` em vez de `./abrir-linux.sh`. |
| "Não consegui baixar…" | Confira a internet e abra de novo: ele tenta outra vez. |
| O navegador não abriu | Abra você mesmo: **http://localhost:8790** |
| "O app já está aberto" | Ele já está rodando em outra janela; o navegador abre nele. |
| O QR não aparece | Espere uns segundos. Se não vier, feche a janela do app e abra de novo. |
| "O WhatsApp recusou a conexão" | **Pare de tentar com esse número** (veja o aviso abaixo). |
| O link do YouTube não baixa | O app atualiza o baixador sozinho uma vez por semana. Se continuar falhando, feche o app, apague a pasta `.ferramentas` (dentro da pasta do app) e abra de novo. Ele reinstala tudo atualizado. |
| A figurinha passou de 500 KB | Escolha um trecho menor ou um quadrado mais simples. |

Não achou a solução? [Abra uma "issue" aqui](https://github.com/Alewxdev/FabricaStickerwpp/issues/new/choose) contando o que aconteceu (sem mandar dados pessoais).

## 🔒 Privacidade e segurança

- **Tudo roda no seu computador.** O app não manda suas fotos, vídeos ou áudios pra servidor nenhum. A única coisa enviada é a figurinha pronta, pro seu próprio WhatsApp.
- **Só você acessa.** O app só aceita conexões do próprio computador e recusa pedidos de outros sites.
- **Seu WhatsApp:** o app **só envia pra você mesmo** e **não lê suas conversas**. Não existe código no app que leia mensagens. O login fica salvo na pasta `zap/sessao` (**não compartilhe essa pasta**). Pra desconectar, clique em **Desconectar** no app ou, no celular, em **Aparelhos conectados**.
- **O que o app baixa na primeira vez**, sempre de fontes oficiais, sem pedir senha de administrador e só dentro da pasta do app:
  - o [Python portátil da Astral](https://github.com/astral-sh/python-build-standalone), conferido pela assinatura SHA-256;
  - o [Node.js](https://nodejs.org), também conferido pelo SHA-256, só se o seu computador não tiver;
  - as bibliotecas do app, pelo `pip` e pelo `npm`.

  Pra desinstalar, é só apagar a pasta.

### ⚠️ Aviso importante sobre o WhatsApp

A figurinha **com som** é enviada pelo [Baileys](https://github.com/WhiskeySockets/Baileys), um jeito **não oficial** de conectar no WhatsApp. Isso vai contra os termos do WhatsApp e **pode levar ao bloqueio do número**. O app faz o mínimo possível (só manda figurinha pra você mesmo, de vez em quando), mas o risco existe. **Use por sua conta.** Se preferir, use um número que não seja o principal.

Sem conectar o WhatsApp, o resto funciona normalmente: você baixa o `.webp` e o `.mp4` e manda do jeito que quiser.

Use o download do YouTube só com vídeos que você tem direito de usar.

---

## 🛠️ Para quem programa

<details>
<summary>Como o projeto funciona por dentro</summary>

- `abrir-windows.bat` / `abrir-mac.command` / `abrir-linux.sh`: baixam um Python 3.12 portátil (com o SHA-256 fixado no script) pra `.ferramentas/` e chamam o `iniciar.py`.
- `iniciar.py`: instala `requirements.txt` (Pillow, imageio-ffmpeg com o ffmpeg dentro, yt-dlp), baixa o Node 22 LTS se não houver um Node 20+, roda `npm ci` em `zap/` e sobe o servidor junto com a ponte do WhatsApp. Opções: `--so-instalar`, `--reinstalar`, `--sem-navegador`, `--sim`. Use `FIG_DETALHES=1` pra ver os comandos.
- `server.py`: servidor HTTP local (só `127.0.0.1`, confere `Host` e `Origin`) que corta e converte com o ffmpeg e monta o `.webp` com o Pillow.
- `zap/enviar.mjs`: ponte com o WhatsApp (Baileys). Só aceita pedidos do `server.py`, que usa uma senha aleatória criada a cada execução. Só envia pro próprio número e não tem nenhum handler de mensagens recebidas.
- `zap/figurinha-som.mjs`: monta a mensagem de figurinha com som. Foi adaptado de [whatsapp-figurinhas-com-som](https://github.com/coelhobugado/whatsapp-figurinhas-com-som) (MIT).
- Portas: `FIGURINHA_PORTA` (padrão 8790) e `FIGURINHA_PORTA_ZAP` (padrão 8791).
- Testes: `testes/teste_rapido.py` (figurinhas e segurança) e `testes/teste_abrir.py` (abre e fecha o app). Rodam no GitHub Actions em Windows, Mac e Linux (x86_64 e ARM64).

</details>

## 📄 Licença

MIT. Veja [`LICENSE`](LICENSE) e [`zap/LICENSE-terceiros.txt`](zap/LICENSE-terceiros.txt).
