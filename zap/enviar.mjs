/**
 * Ponte local entre o app de figurinhas e o SEU WhatsApp.
 *
 * Segurança (o que este programa NÃO faz, de propósito):
 *  - não lê nem responde mensagens de ninguém (não existe handler de mensagens recebidas);
 *  - só envia para o seu próprio número (chat "Eu / Mensagem para mim");
 *  - não baixa links nem usa serviços de terceiros;
 *  - só escuta em 127.0.0.1 e só aceita pedidos do servidor do app (cabeçalho secreto);
 *  - só lê arquivos de dentro da pasta figurinhas do app.
 * A sessão fica em zap/sessao (permissão só do seu usuário). Para desconectar, use o
 * botão "Desconectar" no app ou, no celular, Aparelhos conectados › sair.
 */
import http from 'node:http';
import { chmod, mkdir, readFile, realpath, rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import makeWASocket, { DisconnectReason, jidNormalizedUser, useMultiFileAuthState } from '@whiskeysockets/baileys';
import pino from 'pino';
import QRCode from 'qrcode';
import { enviaFigurinhaComSom } from './figurinha-som.mjs';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const SESSAO = path.join(AQUI, 'sessao');
const SAIDA = path.resolve(AQUI, '..', 'figurinhas');
const PORTA = Number(process.env.FIGURINHA_PORTA_ZAP) || 8791;
const SEGREDO = process.env.FIGURINHA_SEGREDO || '';
if (SEGREDO.length < 16) {
  console.error('Rode pelo abrir.command (falta o FIGURINHA_SEGREDO).');
  process.exit(1);
}

const logger = pino({ level: 'silent' });
let sock = null;
let estado = { estado: 'conectando' };
let tentativa = 0;
let timer;

const log = (...a) => console.log(`[zap ${new Date().toLocaleTimeString('pt-BR')}]`, ...a);

async function conecta() {
  await mkdir(SESSAO, { recursive: true, mode: 0o700 });
  await chmod(SESSAO, 0o700).catch(() => {});
  const { state, saveCreds } = await useMultiFileAuthState(SESSAO);
  const atual = makeWASocket({
    auth: state, logger,
    markOnlineOnConnect: false,           // não aparece "online" pros outros
    syncFullHistory: false,
    shouldSyncHistoryMessage: () => false, // não baixa suas conversas
    browser: ['Figurinha local', 'Desktop', '1.0'],
  });
  sock = atual;
  atual.ev.on('creds.update', () => saveCreds().catch(e => log('Erro ao salvar sessão:', e.message)));
  atual.ev.on('connection.update', async ({ connection, lastDisconnect, qr }) => {
    if (qr) {
      estado = { estado: 'qr', qr: await QRCode.toDataURL(qr, { margin: 1, width: 320 }) };
      log('Esperando escanear o QR (aparece no app).');
    }
    if (connection === 'open') {
      tentativa = 0;
      const numero = jidNormalizedUser(atual.user.id).split('@')[0];
      estado = { estado: 'conectado', final: numero.slice(-4) };
      log(`Conectado (número final ${numero.slice(-4)}).`);
    }
    if (connection === 'close' && sock === atual) {
      const cod = lastDisconnect?.error?.output?.statusCode;
      if (cod === DisconnectReason.loggedOut) {
        estado = { estado: 'deslogado' };
        log('Desconectado pelo celular. Apagando a sessão e gerando QR novo.');
        await rm(SESSAO, { recursive: true, force: true });
        tentativa = 0;
      } else if (cod === DisconnectReason.forbidden) {
        estado = { estado: 'bloqueado' };
        log('O WhatsApp recusou a conexão (403). Parando para não insistir.');
        return;
      } else if (cod === DisconnectReason.connectionReplaced) {
        estado = { estado: 'erro', msg: 'Outra cópia abriu essa sessão.' };
        return;
      }
      const espera = cod === DisconnectReason.restartRequired ? 500 : Math.min(60_000, 1000 * 2 ** Math.min(tentativa++, 6));
      if (estado.estado === 'conectado') estado = { estado: 'conectando' };
      clearTimeout(timer);
      timer = setTimeout(() => conecta().catch(e => log('Falha ao reconectar:', e.message)), espera);
    }
  });
  // De propósito: nenhum atual.ev.on('messages.upsert'). Este programa não lê mensagens.
}

async function arquivoSeguro(nome, ext) {
  if (typeof nome !== 'string' || !/^[\w.-]+$/.test(nome) || !nome.endsWith(ext)) throw new Error('Arquivo inválido.');
  const real = await realpath(path.join(SAIDA, nome));
  if (path.dirname(real) !== await realpath(SAIDA)) throw new Error('Arquivo fora da pasta.');
  return readFile(real);
}

function responde(res, cod, obj) {
  const corpo = JSON.stringify(obj);
  res.writeHead(cod, { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(corpo) });
  res.end(corpo);
}

const servidor = http.createServer(async (req, res) => {
  try {
    if (req.headers['x-figurinha'] !== SEGREDO || !/^(127\.0\.0\.1|localhost):\d+$/.test(req.headers.host || ''))
      return responde(res, 403, { erro: 'proibido' });
    if (req.method === 'GET' && req.url === '/estado') return responde(res, 200, estado);
    if (req.method === 'POST' && req.url === '/enviar') {
      if (estado.estado !== 'conectado' || !sock?.user) return responde(res, 409, { erro: 'O WhatsApp não está conectado.' });
      let corpo = '';
      for await (const pedaco of req) { corpo += pedaco; if (corpo.length > 10_000) throw new Error('Pedido grande demais.'); }
      const p = JSON.parse(corpo);
      const webp = await arquivoSeguro(p.webp, '.webp');
      const ogg = await arquivoSeguro(p.ogg, '.ogg');
      if (webp.length > 500_000) throw new Error('A figurinha passou de 500 KB.');
      const eu = jidNormalizedUser(sock.user.id);   // só e sempre para você mesmo
      const id = await enviaFigurinhaComSom(sock, eu, { webp, ogg, duracaoMs: Number(p.duracaoMs) || 3000 });
      log('Figurinha com som enviada pra você mesmo.');
      return responde(res, 200, { ok: true, id });
    }
    if (req.method === 'POST' && req.url === '/sair') {
      await sock?.logout().catch(() => {});
      await rm(SESSAO, { recursive: true, force: true });
      estado = { estado: 'conectando' };
      setTimeout(() => conecta().catch(() => {}), 1000);
      return responde(res, 200, { ok: true });
    }
    responde(res, 404, { erro: 'não achei' });
  } catch (e) {
    log('Erro:', e.message);
    responde(res, 400, { erro: e.message });
  }
});

process.on('unhandledRejection', e => log('Erro não tratado:', e?.message || e));
// aberta pelo iniciar.py: quando o app fecha (o "cano" de entrada fecha), a ponte fecha junto
if (process.env.FIGURINHA_FECHA_JUNTO === '1') {
  process.stdin.on('end', () => process.exit(0));
  process.stdin.on('error', () => process.exit(0));
  process.stdin.resume();
}
servidor.on('error', e => {
  log(e.code === 'EADDRINUSE' ? `A porta ${PORTA} já está em uso (outra cópia aberta?).` : 'Erro: ' + e.message);
  process.exit(1);
});
servidor.listen(PORTA, '127.0.0.1', () => log(`Ponte do WhatsApp em 127.0.0.1:${PORTA}`));
await conecta();
