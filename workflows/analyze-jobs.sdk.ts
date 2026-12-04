const schedule = trigger({
  type: 'n8n-nodes-base.scheduleTrigger', version: 1.4,
  config: { name: 'A cada minuto', parameters: { rule: { interval: [{ field: 'minutes', minutesInterval: 1 }] } }, position: [0, 0] },
  output: [{ timestamp: '2026-12-03T22:00:00Z' }]
});
const claim = node({
  type: 'n8n-nodes-base.httpRequest', version: 4.5,
  config: { name: 'Reservar job', parameters: { method: 'POST', url: 'http://api:8000/internal/jobs/claim', authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth', options: { timeout: 10000 } }, credentials: { httpHeaderAuth: newCredential('X-Integration-Key') }, position: [240, 0] },
  output: [{ id: 1, conversation_id: 1, conversation_revision: 1, attempts: 1, token: 'claim-token' }]
});
const hasJob = ifElse({
  version: 2.4,
  config: { name: 'Tem job?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict', version: 2 }, conditions: [{ leftValue: expr('{{ $json.id }}'), rightValue: 0, operator: { type: 'number', operation: 'gt' } }], combinator: 'and' } }, position: [480, 0] },
  output: [{ id: 1, token: 'claim-token' }]
});
const context = node({
  type: 'n8n-nodes-base.httpRequest', version: 4.5,
  config: { name: 'Obter contexto', parameters: { method: 'GET', url: expr("http://api:8000/internal/jobs/{{ $('Reservar job').item.json.id }}/context"), authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth', sendHeaders: true, headerParameters: { parameters: [{ name: 'X-Job-Token', value: expr("{{ $('Reservar job').item.json.token }}") }] }, options: { timeout: 10000 } }, credentials: { httpHeaderAuth: newCredential('X-Integration-Key') }, position: [720, 0] },
  output: [{ conversation_id: 1, conversation_revision: 1, messages: [{ id: 1, text: 'Quanto custa?', provider_timestamp: '2026-12-03T22:00:00Z' }] }]
});
const simulate = node({
  type: 'n8n-nodes-base.code', version: 2,
  config: { name: 'Simular análise', parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: "const context = $input.first().json;\nconst job = $('Reservar job').first().json;\nconst messages = Array.isArray(context.messages) ? context.messages : [];\n\nif (!job?.id || !job?.token || messages.length === 0) {\n  throw new Error('Invalid job context');\n}\n\nconst last = messages[messages.length - 1];\nconst text = String(last.text ?? '').trim();\nif (!text) {\n  throw new Error('Empty job context');\n}\n\nconst normalized = text.toLocaleLowerCase('pt-BR');\nlet intent = 'indefinida';\nlet temperature = 'indefinido';\nlet rationale = 'Nenhuma regra de classificação foi acionada.';\nlet nextStep = 'Revisar a conversa antes de responder.';\n\nif (/\\b(n[aã]o tenho interesse|sem interesse|n[aã]o quero)\\b/u.test(normalized)) {\n  intent = 'sem_interesse';\n  temperature = 'frio';\n  rationale = 'A última mensagem expressa desinteresse.';\n  nextStep = 'Registrar o desinteresse e não insistir.';\n} else if (/\\b(agendar|agendamento|marcar hor[aá]rio|reservar)\\b/u.test(normalized)) {\n  intent = 'agendamento';\n  temperature = 'quente';\n  rationale = 'A última mensagem menciona agendamento.';\n  nextStep = 'Confirmar data, horário e disponibilidade.';\n} else if (/\\b(pre[cç]o|valor|quanto custa|or[cç]amento)\\b/u.test(normalized)) {\n  intent = 'pedido_de_preco';\n  temperature = 'morno';\n  rationale = 'A última mensagem pergunta sobre preço ou orçamento.';\n  nextStep = 'Esclarecer o serviço ou produto e informar o preço.';\n} else if (/\\b(comprar|quero|tenho interesse|gostaria)\\b/u.test(normalized)) {\n  intent = 'interesse_no_produto';\n  temperature = 'morno';\n  rationale = 'A última mensagem indica interesse.';\n  nextStep = 'Perguntar o que o cliente procura.';\n}\n\nreturn [{\n  json: {\n    token: job.token,\n    intent,\n    temperature,\n    rationale,\n    summary: `Classificação simulada da última mensagem: ${text.slice(0, 1400)}`,\n    next_step: nextStep,\n    evidence_message_ids: [last.id],\n    model_name: 'leadflow-rule-simulator',\n    prompt_version: 'sim-v1',\n  },\n}];" }, position: [960, 0] },
  output: [{ token: 'claim-token', intent: 'pedido_de_preco', temperature: 'morno', rationale: 'A última mensagem pergunta sobre preço ou orçamento.', summary: 'Classificação simulada da última mensagem: Quanto custa?', next_step: 'Esclarecer o serviço ou produto e informar o preço.', evidence_message_ids: [1], model_name: 'leadflow-rule-simulator', prompt_version: 'sim-v1' }]
});
const complete = node({
  type: 'n8n-nodes-base.httpRequest', version: 4.5,
  config: { name: 'Salvar análise', parameters: { method: 'POST', url: expr("http://api:8000/internal/jobs/{{ $('Reservar job').item.json.id }}/complete"), authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth', sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr('{{ $json }}'), options: { timeout: 10000 } }, credentials: { httpHeaderAuth: newCredential('X-Integration-Key') }, position: [1200, 0] },
  output: [{ status: 'completed', analysis_id: 1, conversation_revision: 1 }]
});
export default workflow('leadflow-simulated-analysis', 'LeadFlow - Analisar jobs (simulador)', { settings: { timezone: 'America/Sao_Paulo', executionTimeout: 120, saveDataSuccessExecution: 'none', saveDataErrorExecution: 'none' } })
  .add(schedule)
  .to(claim)
  .to(hasJob.onTrue(context.to(simulate.to(complete))));
