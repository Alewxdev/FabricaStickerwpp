# Segurança

Achou uma falha de segurança? **Não abra uma issue pública.** Use o botão
**"Report a vulnerability"** na aba [Security](https://github.com/Alewxdev/FabricaStickerwpp/security/advisories/new) deste repositório.

O que o app promete (e queremos saber se algo quebrar isso):

- o servidor só aceita conexões de `127.0.0.1` / `localhost` e recusa pedidos de outros sites (`Host` e `Origin`);
- a ponte do WhatsApp só aceita pedidos do próprio app (senha aleatória por execução), só envia pro próprio número e não lê mensagens;
- só arquivos da pasta `figurinhas/` podem ser enviados;
- os downloads da primeira vez (Python e Node.js) são conferidos por SHA-256.
