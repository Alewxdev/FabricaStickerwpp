# Fábrica de Figurinhas 🟢

Faça **figurinhas animadas do WhatsApp, com som**, direto no seu Mac:

- 🎬 **De um vídeo**: um arquivo seu ou um link do YouTube. Você escolhe o trecho (até 10 s) e o pedaço da tela.
- 🖼 **De uma foto + um áudio**: um arquivo de som, o som de um vídeo ou uma gravação feita na hora no microfone.
- ✍️ Texto estilo meme, velocidade do vídeo e movimento na foto (pulsando, tremendo, balançando).
- 🔊 Um botão manda a figurinha **com som** pro seu próprio WhatsApp (chat "Eu"). De lá é só favoritar.

Tudo roda **no seu computador**. Nada vai pra servidor nenhum, a não ser o próprio WhatsApp na hora de enviar.

## Instalar (uma vez)

Precisa de um **Mac** com [Homebrew](https://brew.sh).

```sh
git clone https://github.com/Alewxdev/FabricaStickerwpp.git
cd FabricaStickerwpp
./instalar.command
```

O instalador confere se você tem `python3`, `ffmpeg` e `node`. Se faltar algum, ele pergunta antes de instalar pelo Homebrew. As bibliotecas ficam dentro da pasta do projeto (`.venv` e `zap/node_modules`) e não mexem no resto do sistema.

## Usar

Clique duas vezes em **`abrir.command`** (ou rode `./abrir.command`). O navegador abre em `http://localhost:8790`.

Pra mandar com som, conecte o WhatsApp uma vez: o app mostra um QR. No celular, vá em **WhatsApp → Configurações → Aparelhos conectados → Conectar um aparelho**. Pra desconectar, use o botão **Desconectar** no app ou saia pelo celular.

Os arquivos que você fizer ficam na pasta `figurinhas/`. Os vídeos e fotos que você mandou ficam em `trabalho/` e são apagados depois de 1 dia.

## Privacidade e segurança

- O app só escuta em `127.0.0.1`: ninguém da sua rede ou da internet acessa.
- Ele recusa pedidos de outros sites (confere `Origin` e `Host`, o que bloqueia CSRF e DNS rebinding).
- A ponte do WhatsApp (`zap/enviar.mjs`):
  - **só envia pro seu próprio número**;
  - **não lê suas mensagens** (não existe nenhum código que receba mensagens);
  - só aceita pedidos do app, por meio de uma senha aleatória criada a cada vez que você abre;
  - só lê arquivos da pasta `figurinhas/`.
- O login do WhatsApp fica em `zap/sessao/`, com permissão só do seu usuário. **Nunca compartilhe essa pasta.** Ela já está no `.gitignore`.

### ⚠️ Aviso importante

A figurinha com som é enviada pelo [Baileys](https://github.com/WhiskeySockets/Baileys), um cliente **não oficial** do WhatsApp. Usar cliente não oficial vai contra os termos do WhatsApp e **pode levar ao bloqueio do número**. O app usa o mínimo possível (só envia pra você mesmo), mas o risco existe. Use por sua conta e, se quiser, com um número que não seja o principal. Se o app mostrar "o WhatsApp recusou a conexão", pare de tentar com esse número.

Sem conectar o WhatsApp, o resto funciona normalmente: você baixa o `.webp` (sem som) e o `.mp4`.

Baixar vídeos do YouTube pode ir contra os termos do YouTube e os direitos de quem fez o vídeo. Use só com conteúdo que você pode usar.

## Problemas comuns

| Problema | Solução |
|---|---|
| "WhatsApp: desligado" | Rode o `./instalar.command` de novo e abra pelo `abrir.command`. |
| Link do YouTube não baixa | Atualize o yt-dlp: `.venv/bin/pip install -U yt-dlp yt-dlp-ejs` |
| "Seu ffmpeg não tem libopus" | `brew reinstall ffmpeg` |
| O Mac diz que o `.command` não pode ser aberto | Clique com o botão direito → Abrir, ou rode pelo Terminal. |

## Licença

MIT (veja `LICENSE`). A montagem da figurinha com som (`zap/figurinha-som.mjs`) foi adaptada de [whatsapp-figurinhas-com-som](https://github.com/coelhobugado/whatsapp-figurinhas-com-som), que também é MIT (veja `zap/LICENSE-terceiros.txt`).
