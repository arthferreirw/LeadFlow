# LeadFlow

CRM inteligente integrado ao WhatsApp para automatizar a captação de leads, qualificar conversas com IA e organizar o atendimento comercial em um painel Kanban.

**Status: MVP funcional validado localmente (`v0.1.0-rc`).** Captação via Evolution API + n8n, persistência idempotente em PostgreSQL, resposta automática e extração de ficha com Gemini, análise comercial assíncrona com revisão humana, painel Kanban `/crm`, modo de demonstração offline, testes automatizados e CI implementados. Veja o [estado atual](docs/ESTADO_ATUAL.md).

## Arquitetura

```mermaid
flowchart LR
  WA["WhatsApp (Evolution API v2.3.7)"] -->|Webhook POST| N8N["n8n 3.4.2"]
  N8N -->|X-Integration-Key| API["FastAPI + psycopg"]
  API --> PG["PostgreSQL 16.6"]
  N8N -->|Cron 1 min: process-one| API
  API <-->|Análise e Resposta| AI["Gemini API (ou Simulador Demo)"]
  CRM["Kanban Web /crm (HTTP Basic)"] <--> API
```

## Capturas de tela (dados fictícios)

> Todas as telas abaixo usam exclusivamente dados fictícios de demonstração.

### Quadro Kanban com classificação e temperatura pela IA
![Quadro Kanban do LeadFlow com leads fictícios](docs/screenshots/kanban-demo.png)

### Ficha completa do cliente, Análise Comercial (IA) e revisão humana
![Modal da ficha do cliente e análise comercial com revisão humana](docs/screenshots/modal-cliente-demo.png)

### Histórico completo da conversa (Cliente ↔ IA)
![Histórico da conversa e detalhes do lead](docs/screenshots/historico-conversa-demo.png)

## Funcionalidades disponíveis

- **Captação confiável pelo WhatsApp:** normalização no n8n (`workflows/receive-message.json`), descarte explícito de grupos, mensagens próprias, áudios/sem texto e outros eventos, e persistência idempotente no PostgreSQL.
- **Qualificação comercial assíncrona (IA):** fila durável `analysis_jobs` com claim exclusivo (`FOR UPDATE SKIP LOCKED`), descarte de revisões obsoletas (`superseded`), retry com backoff exponencial e classificação de intenção, temperatura (`Quente` / `Morno` / `Frio`), justificativa e próximo passo com revisão humana.
- **Atendimento assistido com Gemini (opcional):** `reply_jobs` com extração automática da ficha do cliente/pet (`conversation_profiles`), classificação de etapa no Kanban e abertura de encaminhamento humano (`handoffs`). Protegido por `AUTO_REPLY_ALLOWED_JIDS` para testes seguros em WhatsApp pessoal.
- **Kanban comercial (`/crm`):** 4 etapas (`Novo contato`, `Em atendimento (IA)`, `Acompanhamento`, `Concluído`), selos de temperatura, modal com ficha editável, botão **Atualizar com IA** e histórico completo da conversa.
- **Operação e segurança:** logs JSON estruturados com `X-Request-ID` (sem segredos nem textos de conversa), `GET /internal/ops/summary`, reprocessamento idempotente, CLI de retenção (`app.retention`), scripts de backup/restore e scanner anti-vazamento (`scripts/check_secrets.py`).

## Stack

| Componente | Tecnologia |
| :--- | :--- |
| Backend | Python 3.12, FastAPI `0.115.6`, Uvicorn `0.34.0`, psycopg `3.2.3` |
| Banco de dados | PostgreSQL `16.6` com migrations SQL versionadas (`001`–`009`) |
| Automação | n8n `3.4.2` (workflows exportados em `workflows/` sem credenciais) |
| WhatsApp | Evolution API `v2.3.7` + Redis `7.4-alpine` |
| IA | Gemini (`gemini-2.5-flash` padrão) + modo simulador local sem API externa |
| Testes e CI | `pytest`, `httpx`, GitHub Actions (`.github/workflows/ci.yml`) |

## Modo Demo (sem WhatsApp nem Gemini)

Qualquer avaliador pode subir o LeadFlow usando apenas Docker + Python, sem contas externas:

```bash
cp .env.example .env
# Opcional: ajuste POSTGRES_PASSWORD, INTEGRATION_KEY e CRM_PASSWORD no .env
docker compose up -d --build
curl http://localhost:8000/health/ready

# Popula 6 leads fictícios em todas as etapas do Kanban (idempotente)
DATABASE_URL="postgresql://leadflow:change-this-locally@127.0.0.1:5432/leadflow" \
  python3 scripts/seed_demo.py

# Simula a chegada e análise determinística de um novo lead
python3 scripts/simulate_demo_event.py
```

Acesse `http://localhost:8000/crm` com `CRM_USERNAME` e `CRM_PASSWORD` do `.env`.

> **Diferença para o Modo Real:** no Modo Demo, os leads têm `instance_id = 'demo'` e são classificados pelo simulador determinístico (`leadflow-rule-simulator`) sem chamadas externas. No Modo Real, suba os perfis `evolution` e `automation` e configure `GEMINI_API_KEY` e `AUTO_REPLY_ALLOWED_JIDS` (veja [INSTALACAO_EVOLUTION.md](docs/INSTALACAO_EVOLUTION.md), [INSTALACAO_N8N.md](docs/INSTALACAO_N8N.md) e [RESPOSTA_AUTOMATICA.md](docs/RESPOSTA_AUTOMATICA.md)).

## Testes, Privacidade e Operação

```bash
# 1. Verificar ausência de .env, credenciais ou números reais versionáveis
python3 scripts/check_secrets.py

# 2. Testes unitários/contrato dos workflows (sem banco)
pytest -v backend/tests/test_workflows.py

# 3. Smoke tests locais contra API e n8n em execução
python3 scripts/smoke_ingestion.py
python3 scripts/smoke_analysis.py
python3 scripts/smoke_n8n.py
```

Consulte [OPERACAO_E_BACKUP.md](docs/OPERACAO_E_BACKUP.md) para backup/restore, retenção de dados, observabilidade e recuperação de jobs.

## Documentação

- [Estado atual](docs/ESTADO_ATUAL.md)
- [Escopo e regras de negócio](docs/ESCOPO.md)
- [Arquitetura](docs/ARQUITETURA.md)
- [Backlog de implementação](docs/BACKLOG.md)
- [Guia de operação e backup](docs/OPERACAO_E_BACKUP.md)
- [Workflows n8n](workflows/README.md) e [Análise assíncrona](workflows/ANALISE.md)
- [Resposta automática](docs/RESPOSTA_AUTOMATICA.md)

## Limitações conhecidas

- Projetado para execução local em `127.0.0.1` com HTTP Basic no `/crm` (não expor diretamente à internet sem proxy HTTPS e gestão dedicada de sessão/segredos).
- Mensagens de áudio, imagem e grupos são descartadas intencionalmente no MVP.
- A exclusão por retenção remove os dados do PostgreSQL local, mas não apaga backups já gerados nem registros em provedores externos.

## Licença

Distribuído sob a licença [MIT](LICENSE).
