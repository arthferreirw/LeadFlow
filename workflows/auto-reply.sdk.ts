const schedule = trigger({
  type: 'n8n-nodes-base.scheduleTrigger', version: 1.4,
  config: { name: 'A cada minuto', parameters: { rule: { interval: [{ field: 'minutes', minutesInterval: 1 }] } }, position: [0, 0] },
  output: [{ timestamp: '2026-12-03T22:00:00Z' }]
});
const processReply = node({
  type: 'n8n-nodes-base.httpRequest', version: 4.5,
  config: {
    name: 'Processar uma resposta',
    parameters: {
      method: 'POST',
      url: 'http://api:8000/internal/replies/process-one',
      authentication: 'genericCredentialType',
      genericAuthType: 'httpHeaderAuth',
      options: { timeout: 90000 }
    },
    credentials: { httpHeaderAuth: newCredential('X-Integration-Key') },
    position: [240, 0]
  },
  output: [{ status: 'sent', job_id: 1 }]
});
export default workflow('leadflow-auto-reply', 'LeadFlow - Resposta automática Gemini', {
  settings: { timezone: 'America/Sao_Paulo', executionTimeout: 120, saveDataSuccessExecution: 'none', saveDataErrorExecution: 'none' }
}).add(schedule).to(processReply);
