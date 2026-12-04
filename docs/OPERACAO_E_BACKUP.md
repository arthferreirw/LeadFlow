# Guia de Operação, Privacidade e Backup — LeadFlow

## 1. Saúde e Observabilidade

- **Liveness:** `GET http://localhost:8000/health/live` → `{"status":"ok"}`
- **Readiness (inclui PostgreSQL):** `GET http://localhost:8000/health/ready` → `{"status":"ok"}`
- **Resumo operacional (autenticado por `X-Integration-Key`):**
  ```bash
  curl -H "X-Integration-Key: SUA_CHAVE" http://localhost:8000/internal/ops/summary
  ```
  Retorna apenas contadores agregados (`total_leads`, `open_handoffs`, `analysis_jobs` e `reply_jobs` por status), sem expor textos de conversa ou números de telefone.
- **Logs estruturados:** a API gera logs JSON com `request_id` (`X-Request-ID`) e metadados numéricos (`lead_id`, `conversation_id`, `job_id`, `status`, `error_code`, `duration_ms`). Tokens, credenciais, textos de mensagens e JIDs são excluídos dos logs.

## 2. Recuperação e Reprocessamento de Jobs

- **Lease expirado:** jobs que ficarem presos em `processing` por mais de 5 minutos são automaticamente retomados na próxima execução do agendador.
- **Reprocessar análise de uma conversa:**
  ```bash
  curl -X POST -H "X-Integration-Key: SUA_CHAVE" \
    http://localhost:8000/internal/conversations/123/reprocess
  ```
  Protegido por idempotência e rate-limit de 60 segundos (`HTTP 409` se já houver job pendente ou recente).

## 3. Privacidade, Proteção do WhatsApp Pessoal e Retenção

- **Trava de número de teste:** enquanto conectado a um WhatsApp pessoal, mantenha `AUTO_REPLY_ALLOWED_JIDS` preenchido apenas com o JID de teste no `.env`. Isso impede respostas automáticas para outros contatos pessoais.
- **O que sai para a IA externa (Gemini):** apenas até as últimas 20 mensagens da conversa (texto) e o `BUSINESS_CONTEXT` configurado no `.env`. Para operar sem enviar nada a provedores externos, desative `AUTO_REPLY_ENABLED=false` e utilize o simulador local (`scripts/simulate_demo_event.py` ou `workflows/analyze-jobs.json`).
- **Verificação contra vazamentos antes de qualquer commit:**
  ```bash
  python3 scripts/check_secrets.py
  ```
  Bloqueia `.env`, backups, credenciais em `workflows/*.json`, chaves `AIza...` e JIDs reais de WhatsApp.
- **Retenção de dados (dry-run por padrão):**
  ```bash
  # Simular remoção de leads de teste com prefixo 'smoke-'
  sudo docker compose exec -T api python -m app.retention --instance-prefix smoke-

  # Aplicar remoção de leads sem atualização há mais de 90 dias
  sudo docker compose exec -T api python -m app.retention --days 90 --apply
  ```
  A remoção apaga o lead e todos os registros vinculados (`conversations`, `messages`, `analysis_jobs`, `lead_analyses`, `reply_jobs`, `handoffs`, `conversation_profiles`) em transação única (`ON DELETE CASCADE`).
  *Limitação:* a exclusão na aplicação não apaga automaticamente arquivos de backup já gerados em `backups/` nem registros internos mantidos por provedores externos (WhatsApp/Gemini).

## 4. Backup e Restauração

Os backups ficam na pasta `backups/` (ignorada pelo `.gitignore` e com permissão restrita `700`/`600`).

1. **Gerar backup do PostgreSQL:**
   ```bash
   bash scripts/backup_db.sh
   ```
2. **Testar restauração em banco isolado (sem afetar o banco principal):**
   ```bash
   bash scripts/restore_db.sh backups/leadflow-YYYYMMDD-HHMMSS.sql.gz leadflow_restore_test
   ```
3. **Backup de workflows e chave do n8n:**
   - Os workflows sem credenciais ficam versionados em `workflows/*.json`.
   - Guarde `N8N_ENCRYPTION_KEY` do `.env` em um cofre de senhas fora do repositório; sem ela, credenciais restauradas no volume `n8n_data` não podem ser descriptografadas.

## 5. Parada, Reinício e Persistência

```bash
# Subir todos os perfis
sudo docker compose --profile evolution --profile automation up -d

# Reiniciar mantendo volumes persistentes (PostgreSQL, Redis, Evolution e n8n)
sudo docker compose --profile evolution --profile automation restart

# Conferir status e prontidão
sudo docker compose --profile evolution --profile automation ps
curl http://localhost:8000/health/ready
```
