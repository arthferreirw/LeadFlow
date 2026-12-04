const context = $input.first().json;
const job = $('Reservar job').first().json;
const messages = Array.isArray(context.messages) ? context.messages : [];

if (!job?.id || !job?.token || messages.length === 0) {
  throw new Error('Invalid job context');
}

const last = messages[messages.length - 1];
const text = String(last.text ?? '').trim();
if (!text) {
  throw new Error('Empty job context');
}

const normalized = text.toLocaleLowerCase('pt-BR');
let intent = 'indefinida';
let temperature = 'indefinido';
let rationale = 'Nenhuma regra de classificação foi acionada.';
let nextStep = 'Revisar a conversa antes de responder.';

if (/\b(n[aã]o tenho interesse|sem interesse|n[aã]o quero)\b/u.test(normalized)) {
  intent = 'sem_interesse';
  temperature = 'frio';
  rationale = 'A última mensagem expressa desinteresse.';
  nextStep = 'Registrar o desinteresse e não insistir.';
} else if (/\b(agendar|agendamento|marcar hor[aá]rio|reservar)\b/u.test(normalized)) {
  intent = 'agendamento';
  temperature = 'quente';
  rationale = 'A última mensagem menciona agendamento.';
  nextStep = 'Confirmar data, horário e disponibilidade.';
} else if (/\b(pre[cç]o|valor|quanto custa|or[cç]amento)\b/u.test(normalized)) {
  intent = 'pedido_de_preco';
  temperature = 'morno';
  rationale = 'A última mensagem pergunta sobre preço ou orçamento.';
  nextStep = 'Esclarecer o serviço ou produto e informar o preço.';
} else if (/\b(comprar|quero|tenho interesse|gostaria)\b/u.test(normalized)) {
  intent = 'interesse_no_produto';
  temperature = 'morno';
  rationale = 'A última mensagem indica interesse.';
  nextStep = 'Perguntar o que o cliente procura.';
}

return [{
  json: {
    token: job.token,
    intent,
    temperature,
    rationale,
    summary: `Classificação simulada da última mensagem: ${text.slice(0, 1400)}`,
    next_step: nextStep,
    evidence_message_ids: [last.id],
    model_name: 'leadflow-rule-simulator',
    prompt_version: 'sim-v1',
  },
}];
