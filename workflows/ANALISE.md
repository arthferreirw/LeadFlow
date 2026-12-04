# Análise assíncrona de jobs

O LeadFlow possui dois modos para processar `analysis_jobs` e gravar em `lead_analyses`:

## 1. Modo Gemini (recomendado)

- **Workflow:** `workflows/analyze-jobs-gemini.json` (`LeadFlow - Analisar jobs (Gemini)`, exportado desativado e sem credenciais).
- **Funcionamento:** o n8n executa a cada minuto `POST http://api:8000/internal/analysis/process-one` autenticado com a credencial Header Auth `X-Integration-Key`.
- **Backend (`backend/app/analysis.py`):**
  - Reserva no máximo um job por execução (`FOR UPDATE SKIP LOCKED`, lease de 5 minutos).
  - Descarta jobs obsoletos (`superseded`) antes de chamar o Gemini quando a conversa já tem revisão mais nova.
  - Limita a 3 tentativas (`MAX_ANALYSIS_ATTEMPTS = 3`) com backoff exponencial (`1`, `2`, `4` minutos) e grava `last_error_code` em caso de falha.
  - Chama o Gemini (`GEMINI_MODEL`, padrão `gemini-2.5-flash`) com `maxOutputTokens=550` e `temperature=0.2`, validando estritamente `intent`, `temperature`, `rationale`, `summary`, `next_step` e `evidence_message_ids`.
  - Os resultados aparecem no Kanban `/crm` (badge de temperatura no card, box de Análise Comercial no modal/detalhe e botões de revisão humana **Confirmar análise** / **Descartar**).
  - Pode ser pausado definindo `ANALYSIS_ENABLED=false` no `.env`.
- **Inspeção:** `GET /internal/analysis/jobs` lista os 20 jobs mais recentes com status, tentativas e último erro.

## 2. Modo simulador (fallback sem IA externa)

O workflow `workflows/analyze-jobs.json` (`LeadFlow - Analisar jobs (simulador)`) continua disponível para demonstrações sem `GEMINI_API_KEY`. Ele usa `/internal/jobs/claim`, `/context` e `/complete`, classificando a última mensagem por regras determinísticas (`model_name: leadflow-rule-simulator`, `prompt_version: sim-v1`). Ao ativar o modo Gemini no n8n, desative o workflow do simulador para que não disputem a mesma fila.
