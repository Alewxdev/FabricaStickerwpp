/**
 * Monta e envia a "figurinha com som" do WhatsApp.
 *
 * Adaptado de src/sound-sticker.ts do projeto whatsapp-figurinhas-com-som
 * (https://github.com/coelhobugado/whatsapp-figurinhas-com-som), licença MIT,
 * Copyright (c) Gabriel Fonseca Silva. Aviso da licença em LICENSE-terceiros.txt.
 *
 * O WhatsApp representa a figurinha sonora como uma StickerMessage que carrega uma
 * AudioMessage no campo 26, embrulhada num FutureProofMessage no campo 134 de Message:
 *
 *   Message
 *    └─ 134 FutureProofMessage
 *         └─ 1 Message
 *              └─ 26 StickerMessage (WebP animado)
 *                   └─ 26 AudioMessage (Ogg/Opus + streamingSidecar)
 *
 * Esses campos não existem no protobuf do Baileys 7.0.0-rc14, então os bytes são montados
 * aqui. O formato veio de engenharia reversa e pode mudar em versões futuras do WhatsApp.
 */
import { createCipheriv, createHash, createHmac, timingSafeEqual } from 'node:crypto';
import { generateWAMessageFromContent, getMediaKeys, prepareWAMessageMedia, proto } from '@whiskeysockets/baileys';

const CAMPO_FIGURINHA = 26;     // Message.stickerMessage
const CAMPO_AUDIO = 26;         // StickerMessage.<áudio>
const CAMPO_ENVELOPE = 134;     // Message.<FutureProofMessage da figurinha sonora>
const CAMPO_FUTURE_PROOF = 1;
const BLOCO_SIDECAR = 64 * 1024;

export const MARCA = Symbol.for('figurinha-zap.envelope');

function varint(valor) {
  const bytes = [];
  do {
    let b = valor % 128;
    valor = Math.floor(valor / 128);
    if (valor) b |= 0x80;
    bytes.push(b);
  } while (valor);
  return Buffer.from(bytes);
}

/** Campo protobuf "length-delimited" (wire type 2). */
function campo(numero, conteudo) {
  return Buffer.concat([varint(numero * 8 + 2), varint(conteudo.length), conteudo]);
}

function montaEnvelope(figurinha, audio) {
  const bytesFigurinha = Buffer.concat([
    proto.Message.StickerMessage.encode(figurinha).finish(),
    campo(CAMPO_AUDIO, proto.Message.AudioMessage.encode(audio).finish()),
  ]);
  return campo(CAMPO_FUTURE_PROOF, campo(CAMPO_FIGURINHA, bytesFigurinha));
}

let encoderTrocado = false;
/** Para mensagens marcadas, troca o campo 26 pelo envelope 134. As outras passam direto. */
function trocaEncoder() {
  if (encoderTrocado) return;
  const original = proto.Message.encode;
  proto.Message.encode = function encode(msg, writer) {
    const envelope = msg?.[MARCA];
    if (!envelope) return original.call(proto.Message, msg, writer);
    const { stickerMessage: _soPraBaileysMarcarSticker, ...resto } = msg;
    const out = original.call(proto.Message, resto, writer);
    out.uint32(CAMPO_ENVELOPE * 8 + 2).bytes(envelope);
    return out;
  };
  encoderTrocado = true;
}

/** streamingSidecar do áudio: HMAC-SHA256 (10 bytes) de cada bloco de 64 KiB do arquivo cifrado. */
async function sidecar(audio, mediaKey, fileEncSha256) {
  const { iv, cipherKey, macKey } = await getMediaKeys(Buffer.from(mediaKey), 'audio');
  const c = createCipheriv('aes-256-cbc', cipherKey, iv);
  const cifrado = Buffer.concat([c.update(audio), c.final()]);
  const mac = createHmac('sha256', macKey).update(iv).update(cifrado).digest().subarray(0, 10);
  const hash = createHash('sha256').update(cifrado).update(mac).digest();
  if (hash.length !== fileEncSha256.length || !timingSafeEqual(hash, Buffer.from(fileEncSha256)))
    throw new Error('O áudio cifrado não confere com o que foi enviado.');
  const partes = [];
  for (let i = 0; i < cifrado.length; i += BLOCO_SIDECAR) {
    const anterior = i === 0 ? iv : cifrado.subarray(i - 16, i);
    partes.push(createHmac('sha256', macKey).update(anterior).update(cifrado.subarray(i, i + BLOCO_SIDECAR)).digest().subarray(0, 10));
  }
  return Buffer.concat(partes);
}

/** Sobe a figurinha (.webp) e o som (.ogg/opus), monta a mensagem sonora e envia para `jid`. */
export async function enviaFigurinhaComSom(sock, jid, { webp, ogg, duracaoMs }) {
  const opcoes = { upload: sock.waUploadToServer, mediaUploadTimeoutMs: 60_000 };
  const visual = await prepareWAMessageMedia({ sticker: webp, isAnimated: true, width: 512, height: 512 }, opcoes);
  const som = await prepareWAMessageMedia({
    audio: ogg, mimetype: 'audio/ogg; codecs=opus', seconds: Math.max(1, Math.ceil(duracaoMs / 1000)),
  }, opcoes);
  const audioMessage = som.audioMessage;
  if (!visual.stickerMessage || !audioMessage?.mediaKey || !audioMessage.fileEncSha256)
    throw new Error('Falha ao preparar as mídias.');
  audioMessage.streamingSidecar = await sidecar(ogg, audioMessage.mediaKey, audioMessage.fileEncSha256);

  const msg = generateWAMessageFromContent(jid, visual, { userJid: sock.user.id });
  const conteudo = msg.message;
  conteudo.stickerMessage.isAnimated = true;
  conteudo[MARCA] = montaEnvelope(conteudo.stickerMessage, audioMessage);
  trocaEncoder();
  await sock.relayMessage(jid, conteudo, { messageId: msg.key.id });
  return msg.key.id;
}
