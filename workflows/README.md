# Workflow de recebimento (rascunho)

`receive-message.json` é uma cópia **desativada** para importação. O código do nó **Normalizar mensagem** é mantido em `normalize-message.js` e incluído no JSON. A instância local já tem um workflow ativo; importar este arquivo cria outra cópia, sem as credenciais.

O fluxo recebe um POST e normaliza mensagens individuais de texto antes de chamar `POST http://api:8000/internal/messages`. O backend controla a idempotência entre execuções. Eventos fora do escopo seguem pelo nó **Evento ignorado?** e recebem `{"ignored":true,"reason":"..."}` sem chamar o CRM. Os motivos são `group`, `own_message`, `no_text` e `other_event`. Um erro estrutural encerra o fluxo sem confirmação de gravação.

## Configuração antes de testar

1. Importar o JSON em uma instância descartável de n8n na mesma rede Docker da API.
2. No nó **Persistir no CRM**, criar e selecionar uma credencial **Header Auth** com nome de header `X-Integration-Key` e valor igual a `INTEGRATION_KEY` da API. Não colocar a chave no JSON do workflow.
3. Confirmar no editor o tipo e a versão de cada nó e verificar a URL `http://api:8000` de acordo com a rede da instância.
4. Usar a URL de teste do Webhook e o evento fictício abaixo. Não ativar o workflow para tráfego real antes de validar o formato da Evolution API instalada e a autenticação da origem.

```json
{
  "event": "messages.upsert",
  "instance": "demo",
  "data": {
    "key": {"id": "msg-demo-1", "remoteJid": "contato-demo@s.whatsapp.net", "fromMe": false},
    "message": {"conversation": "Olá, gostaria de saber o preço"},
    "messageTimestamp": 1796306400,
    "pushName": "Cliente Exemplo"
  }
}
```

**Resultado esperado:** primeira execução grava o contato e a mensagem com `created: true`; repetir o mesmo JSON responde com `created: false`. Trocar `key.id` gera uma segunda mensagem. Remover `key.id` deve falhar na normalização, sem criar registro. Grupos, mensagens próprias e tipos sem texto retornam um motivo de descarte e não chamam a API do CRM. Um texto individual com timestamp inválido continua gerando erro.

O contrato do evento acima é apenas uma fixture inicial. O LF-010 exige capturar um payload sanitizado da versão escolhida da Evolution API e ajustar o adaptador; o LF-012 exige testar importação, credenciais e execução no n8n real.
