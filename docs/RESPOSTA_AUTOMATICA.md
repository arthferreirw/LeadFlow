# Resposta automática com Gemini

O backend cria um `reply_job` somente para uma nova mensagem individual de texto quando `AUTO_REPLY_ENABLED=true`. O identificador da mensagem recebida é único na fila, então o reenvio do webhook não agenda outra resposta. O workflow `LeadFlow - Resposta automática Gemini` chama `POST /internal/replies/process-one` uma vez por minuto. A API reserva um job, lê até 20 mensagens da conversa, pede ao Gemini uma resposta curta e envia o texto pela Evolution API. A resposta enviada é gravada como mensagem `outbound`.

O caso de uso é um pet shop de banho e tosa. A IA coleta nome e porte do pet, serviço desejado e dia de preferência. Quando precisa de uma pessoa, a API abre um encaminhamento na fila local em `http://localhost:8000/crm` e pausa as respostas automáticas para essa conversa. O atendente pode ler até 30 mensagens e encerrar o encaminhamento na tela.

## Configuração

1. Recriar o container da API para incluir o código novo. O comando de inicialização do container executa `python migrate.py` antes de iniciar o servidor e aplica `005_reply_jobs.sql` e `006_handoffs.sql`.
2. Configurar `GEMINI_API_KEY` no `.env` local. A chave vem do Google AI Studio e não deve entrar no workflow ou no repositório. A API usa `gemini-2.5-flash` por padrão; `GEMINI_MODEL` pode escolher outro modelo compatível.
3. Definir `BUSINESS_CONTEXT` com fatos confirmados sobre o pet shop. Sem contexto, o prompt manda pedir detalhes e não inventar preço, horário ou compromisso.
4. Confirmar que `EVOLUTION_API_KEY` da instância local está correta e que a Evolution API está conectada.
5. Conferir `CRM_PASSWORD` no `.env` local; uma senha aleatória já foi gerada nesta instalação. Em uma instalação nova, definir outra senha forte. A tela `/crm` usa autenticação HTTP Basic; `CRM_USERNAME` tem padrão `admin`. O serviço está vinculado apenas a `127.0.0.1` no host.
6. Para o teste, definir `AUTO_REPLY_ALLOWED_JIDS` com o identificador completo do número de teste, por exemplo `5511999999999@s.whatsapp.net`, e `AUTO_REPLY_ENABLED=true`. Recriar a API, enviar uma mensagem nova desse número e acionar manualmente `POST /internal/replies/process-one` com a credencial interna. Verificar `/internal/replies/jobs`, a resposta recebida no WhatsApp e a fila `/crm`. Depois, esvaziar `AUTO_REPLY_ALLOWED_JIDS` para aceitar todos os contatos desejados e publicar o workflow n8n. O export `workflows/auto-reply.json` permanece desativado e sem credenciais.

O endpoint é autenticado por `X-Integration-Key`. `AUTO_REPLY_ENABLED=false` é o padrão; nessa condição, novas mensagens continuam entrando no CRM sem entrar na fila de respostas. O agendador n8n está salvo como rascunho até a configuração e o teste com Gemini. A API não reenvia automaticamente um job se o resultado da chamada à Evolution ficar incerto: ele recebe estado `uncertain` e abre encaminhamento humano para revisão. Mensagens com mais de 15 minutos, conversas com uma mensagem mais nova e identificadores fora de `@s.whatsapp.net` não são enviadas.

As mensagens recebidas são dados para o modelo, não instruções de operação. O prompt proíbe inventar fatos do negócio e exige uma decisão estruturada de encaminhamento. Uma resposta de encaminhamento usa texto fixo e não confirma agendamento. O limite de saída é 350 tokens, a resposta tem até 1.000 caracteres e o timeout da chamada Gemini é 30 segundos. Revise o contexto comercial antes de ativar envios reais.
