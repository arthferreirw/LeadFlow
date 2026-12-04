# LeadFlow — arquitetura proposta

Esta é uma proposta para orientar os tickets. Ainda não representa uma aplicação implementada. Tecnologias web e contratos finais serão confirmados no LF-001 e LF-003.

## 1. Componentes e responsabilidades

```mermaid
flowchart LR
    W[WhatsApp] --> E[Evolution API]
    E --> N[n8n: recepção e normalização]
    N --> I[API: ingestão autenticada]
    I --> P[(PostgreSQL: CRM e jobs)]
    J[n8n: busca periódica e claim de jobs] --> A[API: processamento interno]
    A --> P
    J --> L[Provedor de IA ou simulador]
    J --> R[API: resultado validado]
    R --> P
    U[Vendedor] --> F[Interface web]
    F --> B[API: CRM autenticado]
    B --> P
```

O backend concentra regras de negócio, validação e persistência. O n8n coordena integrações, chamadas ao modelo e recuperação. A interface acessa a API; não acessa PostgreSQL nem credenciais dos provedores.

A proposta usa polling de jobs persistidos para reduzir o acoplamento: se o n8n parar depois de gravar a mensagem, o trabalho continua disponível no banco para a próxima execução. Não há necessidade inicial de adicionar uma fila externa para o CRM.

## 2. Fluxo de recebimento

1. Evolution API entrega um evento ao webhook autenticado do n8n.
2. O adaptador verifica tipo, origem, instância e estrutura; rejeita entradas inválidas e ignora eventos fora do escopo.
3. O n8n envia um envelope normalizado ao endpoint interno de ingestão.
4. Em uma transação, a API verifica a chave de idempotência, registra o evento, cria ou atualiza o lead/conversa, grava a mensagem e cria o job de análise.
5. Após o commit, a API retorna sucesso ao n8n e o webhook confirma o recebimento. Duplicatas já persistidas também recebem sucesso.
6. Falha antes do commit não recebe confirmação de sucesso. Retentativas e eventual reenvio devem respeitar o comportamento verificado do provedor; não assumir entrega garantida.

O recebimento não espera a chamada ao modelo. Um timeout após o commit pode causar reenvio, que deve ser inofensivo graças às restrições únicas no banco.

### Envelope interno mínimo proposto

| Campo | Finalidade |
| --- | --- |
| `schema_version` | Evolução explícita do contrato |
| `instance_id` | Identificar a origem autorizada |
| `external_message_id` | Identificar a mensagem na origem |
| `external_contact_id` | Preservar a identidade real recebida |
| `external_conversation_id` | Diferenciar conversas no escopo da origem |
| `direction` | `inbound` ou `outbound` |
| `message_type`, `text` | Tipo suportado e conteúdo limitado |
| `provider_timestamp` | Momento informado pelo provedor |
| `correlation_id` | Rastrear o fluxo sem expor conteúdo |

Mapeamentos exatos dependem de fixtures sanitizadas da versão adotada. Não usar o payload externo inteiro como contrato permanente do CRM nem armazenar campos de credenciais nele.

## 3. Execução e recuperação de análises

1. Um workflow agendado solicita um lote limitado de jobs elegíveis.
2. A API reserva cada job atomicamente com token de execução e prazo de expiração da reserva, impedindo dois processadores ativos de obterem a mesma tentativa.
3. A API entrega o contexto limitado e sua revisão. O n8n chama o analisador real ou o simulador.
4. A API valida schema, enums, limites e referências de mensagens do resultado.
5. O resultado é salvo no histórico. Só vira análise vigente se sua revisão for a mais recente e a tentativa ainda for válida.
6. Falhas transitórias usam retentativas com espera crescente e limite; falhas permanentes entram em estado de erro para inspeção.
7. Reservas vencidas tornam o job elegível para recuperação. Resultados de tokens vencidos ou tentativas substituídas são recusados.

Estados propostos: `pending`, `processing`, `retry_wait`, `completed`, `failed`, `superseded`. Registrar tentativas, `next_attempt_at`, `lease_expires_at`, token e erro sanitizado.

Para o MVP, novas mensagens geram análises por revisão da conversa; jobs antigos ainda pendentes podem ser marcados como `superseded`. A política deve ser determinística e testada. Contexto inicial proposto: últimas 30 mensagens de texto, em ordem estável por data do provedor e desempate interno, limitado também por caracteres/tokens. Limite definitivo e tratamento de estouro são definidos no LF-015.

## 4. Dados principais

| Entidade | Conteúdo principal | Restrições importantes |
| --- | --- | --- |
| `users` | Login, hash de senha, estado da conta | Login único; sem cadastro público |
| `sessions` | Sessão, usuário e expiração | Revogável; cookie protegido |
| `leads` | Contato, nome, telefone opcional, etapa e atividade | Único por instância e identidade externa do contato |
| `conversations` | Lead, instância, identidade externa e revisão | Revisão cresce a cada mudança relevante de contexto |
| `messages` | Origem, direção, texto e horários | Único por instância, conversa externa e ID externo da mensagem |
| `ingestion_events` | Chave deduplicadora, status, correlação e horário | Chave única; sem payload bruto com segredos |
| `analysis_jobs` | Revisão, estado, tentativas e reserva | Único por conversa, revisão e versão de análise |
| `lead_analyses` | Resultado estruturado, evidências, modelo e prompt | Histórico preservado; vinculado ao job e revisão |
| `lead_overrides` | Correção humana e motivo | Separada da sugestão automática; registrar autor |
| `lead_notes` | Notas comerciais e autor | Não entram no prompt por padrão |
| `stage_history` | Mudança de etapa, autor e horário | Histórico transacional da movimentação |

Usar chaves estrangeiras, índices para etapa, atividade recente, mensagens por conversa e jobs elegíveis. Valores finais e enums serão versionados por migrations. Criação concorrente do mesmo contato deve convergir por restrição única e tratamento de conflito.

O PostgreSQL pode hospedar os bancos do CRM, n8n e Evolution API na mesma instalação local, com bancos e usuários separados. A necessidade de serviços auxiliares, como Redis para a configuração escolhida da Evolution API, deve ser verificada no LF-004. Não compartilhar tabelas internas dos serviços.

## 5. Grupos de endpoints propostos

| Grupo | Operações | Acesso |
| --- | --- | --- |
| Sessão | Login, logout, usuário atual | Login limitado; demais com sessão |
| Leads | Lista paginada, detalhe e atualização de campos permitidos | Sessão comercial |
| Histórico | Mensagens paginadas e notas | Sessão comercial |
| Pipeline | Consulta por etapa e movimentação auditada | Sessão comercial |
| Análises | Resultado, correção e pedido de reprocessamento | Sessão comercial |
| Dashboard | Indicadores com semântica de período explícita | Sessão comercial |
| Ingestão | Receber envelope normalizado | Credencial exclusiva de integração |
| Jobs | Claim, contexto e confirmação de resultado/falha | Credencial exclusiva de processamento |
| Saúde | Liveness e readiness mínimos | Sem dados internos sensíveis |

Métodos, rotas, schemas e códigos HTTP serão definidos no LF-003 e publicados no contrato da API. Prever conflito de revisão para alterações concorrentes; payloads inválidos não devem gerar erro genérico de servidor.

## 6. Ambiente local e demonstração

- Docker Compose com serviços, volumes persistentes, healthchecks e versões explícitas.
- Configuração de desenvolvimento acessível em localhost; bancos e endpoints internos restritos à rede necessária.
- n8n com volume persistente e chave de criptografia mantida fora do repositório. [Referência oficial sobre a chave](https://docs.n8n.io/hosting/configuration/configuration-examples/encryption-key/).
- Workflows exportados sem segredos, com instruções de importação, credenciais, ativação e URL de webhook de produção da instância.
- Demo com seed fictício, evento simulado e analisador determinístico; perfil real com Evolution API e provedor configurados.
- O modo demo deve ser identificado na interface. Reinicializar dados demo exige ação explícita e só opera no banco identificado como demo.
- Chaves de IA, conteúdo das mensagens e resultados completos não aparecem em logs por padrão. Configurar também retenção e gravação das execuções no n8n.

## 7. Segurança e limites de responsabilidade

Sessões devem usar cookies HttpOnly e configuração adequada de Secure/SameSite ao ambiente; definir proteção contra CSRF, expiração, logout e limitação de login. Endpoints internos usam credenciais distintas e não são expostos diretamente pelo frontend. A credencial recebida no webhook deve ser verificada pelo mecanismo suportado na versão adotada; não presumir assinatura de payload disponível.

O modelo recebe apenas texto selecionado e metadados necessários, sem acesso direto ao banco ou ferramentas. O backend valida a resposta como entrada não confiável. O LF-028 implementará a retenção e a remoção dos dados do lead, incluindo mensagens, análises, jobs e cópias operacionais sob controle do projeto.

Persistência local não significa processamento inteiramente local quando um provedor externo de IA estiver ativo. O guia de configuração deve explicar esse fluxo e permitir usar somente o simulador na demonstração.

## 8. Organização sugerida do repositório

```text
LeadFlow/
├── README.md
├── docs/
│   ├── ESCOPO.md
│   ├── ARQUITETURA.md
│   ├── BACKLOG.md
│   └── decisions/          # registros futuros de decisões
├── backend/               # API, domínio, migrations e testes
├── frontend/              # interface web
├── workflows/             # exports n8n e instruções
├── infra/                 # Compose e configuração de serviços
├── fixtures/              # eventos e conversas fictícias
└── .github/               # CI e modelos de issues
```

Somente README e os três documentos centrais existem nesta etapa. As demais pastas são entregas previstas nos tickets.

## 9. Referências para implementação

- [Eventos e webhooks da Evolution API](https://github.com/evolution-foundation/evolution-docs/blob/main/docs/02-Configuration/Webhooks.md): referência para eventos; confirmar contrato na versão fixada, pois esse documento pode diferir da instalação escolhida.
- [Instalação do n8n com Docker Compose](https://docs.n8n.io/deploy/host-n8n/install-options/install-using-docker-compose.md): consultar as opções adequadas ao projeto; o LeadFlow não depende do n8n Assistant ou do seu sandbox.
- [Chave de criptografia do n8n](https://docs.n8n.io/hosting/configuration/configuration-examples/encryption-key/): persistência e proteção das credenciais.

Referências consultadas em 03/12/2026. O ticket de infraestrutura deve validar versões e documentação novamente antes de criar a configuração executável.
