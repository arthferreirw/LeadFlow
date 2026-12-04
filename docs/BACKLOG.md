# LeadFlow — backlog de implementação

36 tickets para transformar a ideia em um MVP demonstrável no GitHub. Este backlog registra o escopo e os critérios; o andamento verificado e o próximo passo estão em [ESTADO_ATUAL.md](ESTADO_ATUAL.md). Estes tickets são documentação local; nenhuma issue foi criada no GitHub.

## Como usar

Implementar um ticket por vez, respeitando as dependências. Cada ticket pode ser copiado para uma issue, usando seu ID no título, por exemplo: `[LF-011] Persistir a entrada sem duplicações`.

- **P0:** necessário para o fluxo central ou para sua segurança e confiabilidade.
- **P1:** necessário para concluir a experiência e a apresentação desta versão de portfólio, após o caminho central.
- **S:** tarefa concentrada; **M:** várias partes relacionadas; **L:** integração com maior incerteza. São tamanhos relativos, sem compromisso de duração. Dividir tickets L em subtarefas antes de implementar.
- Labels sugeridas: `type:feature`, `type:docs`, `type:test`, `type:infra`, `area:backend`, `area:frontend`, `area:automation`, `area:ai`, `priority:p0`, `priority:p1`.
- Colunas sugeridas no GitHub Projects: **A fazer → Em andamento → Em revisão → Concluído**.

### Definição comum de concluído

Um ticket termina quando seus critérios foram demonstrados, a documentação afetada foi atualizada, nenhuma credencial ou dado real foi incluído e a validação apropriada passou. Para regras de negócio, registrar testes dos casos relevantes. Para textos e ajustes visuais simples, revisão é suficiente. Tickets com integrações precisam registrar versão/configuração e evidência reproduzível, sanitizada.

## M0 — Definições e contratos

**Resultado do marco:** escopo e contratos suficientes para iniciar a implementação sem depender de decisões implícitas.

### LF-001 — Confirmar stack e decisões do MVP

**P0 · S · docs · Depende de:** nenhuma.

**Objetivo:** transformar as propostas técnicas em escolhas explícitas.

**Entregas:** registros em `docs/decisions/` para stack web, modo de integração Evolution, provedor/modelo de IA e estratégia de execução local.

**Critérios de aceite:**

- [ ] Registrar escolha, motivo, alternativa considerada e consequência de cada decisão.
- [ ] Confirmar uma empresa, uma instância e um perfil comercial no MVP.
- [ ] Separar requisitos fixos das escolhas que podem ser substituídas.
- [ ] Não manter nomes ou versões de tecnologias conflitantes entre documentos.

### LF-002 — Fechar regras comerciais e criar cenários fictícios

**P0 · M · docs · Depende de:** LF-001.

**Objetivo:** definir o comportamento esperado antes das integrações.

**Entregas:** regras revisadas de lead, identidade, pipeline, prioridade, dashboard e conjunto de conversas fictícias em `fixtures/`.

**Critérios de aceite:**

- [ ] Definir etapas e comportamento de reabertura manual de oportunidades.
- [ ] Incluir casos de compra explícita, dúvida, suporte, ausência de contexto e falta de interesse.
- [ ] Incluir mensagens próprias, grupo, tipo não suportado, evento duplicado e evento fora de ordem.
- [ ] Registrar os resultados esperados sem inventar dados do cliente.
- [ ] Confirmar a semântica de período e timezone dos indicadores.

### LF-003 — Definir contratos de API, eventos e erros

**P0 · M · backend/automation · Depende de:** LF-001, LF-002.

**Objetivo:** permitir que backend, frontend e workflows sejam construídos com o mesmo contrato.

**Entregas:** especificação inicial de rotas e schemas, envelope interno versionado e exemplos de requisição/resposta.

**Critérios de aceite:**

- [ ] Definir rotas comerciais e internas, seus métodos, autenticação e campos permitidos.
- [ ] Definir paginação, filtros, limites de payload e formato padronizado de erro.
- [ ] Especificar chave de idempotência e comportamento de duplicatas, revisões e conflitos.
- [ ] Definir contratos de claim, contexto, resultado, falha e reprocessamento dos jobs.
- [ ] Diferenciar erros de validação, acesso, indisponibilidade e conflito.

## M1 — Ambiente, banco e acesso

**Resultado do marco:** serviços locais disponíveis, dados persistidos e API comercial protegida.

### LF-004 — Preparar infraestrutura local com Docker Compose

**P0 · L · infra · Depende de:** LF-001.

**Objetivo:** reproduzir o ambiente sem instalações manuais dispersas.

**Entregas:** configuração em `infra/`, variáveis de exemplo sem segredos, volumes e instruções de inicialização.

**Critérios de aceite:**

- [ ] Fixar versões compatíveis de PostgreSQL, n8n e Evolution API, verificadas na documentação das versões adotadas.
- [ ] Incluir dependências auxiliares exigidas pela configuração escolhida da Evolution API.
- [ ] Separar bancos e usuários dos serviços; configurar healthchecks e persistência.
- [ ] Proteger a chave de criptografia do n8n e manter segredos fora do Git.
- [ ] Reiniciar os containers e comprovar que dados/configuração persistem.
- [ ] Restringir exposição de portas e registrar requisitos reais da máquina usada.

### LF-005 — Criar a base do backend

**P0 · M · backend · Depende de:** LF-001, LF-003.

**Objetivo:** estabelecer uma API com configuração previsível e separação de responsabilidades.

**Entregas:** projeto backend, configuração por ambiente, conexão com banco, tratamento de erros, logs e endpoints de saúde.

**Critérios de aceite:**

- [ ] Iniciar localmente com dependências fixadas e instruções reproduzíveis.
- [ ] Falhar com mensagem clara quando faltar configuração obrigatória.
- [ ] Diferenciar serviço vivo de serviço pronto para acessar o banco.
- [ ] Produzir logs com correlação sem imprimir tokens ou corpo de mensagens.
- [ ] Publicar contrato da API coerente com LF-003.

### LF-006 — Criar a base do frontend

**P0 · S · frontend · Depende de:** LF-001, LF-003.

**Objetivo:** preparar a aplicação web para receber as telas comerciais.

**Entregas:** projeto frontend, roteamento, cliente HTTP e componentes básicos.

**Critérios de aceite:**

- [ ] Build e verificação de tipos passam.
- [ ] URL da API é configurável e nenhuma credencial interna vai para o navegador.
- [ ] Definir componentes básicos de formulário, tabela, estado vazio e erro.
- [ ] Padronizar formatação de datas, etapas e temperaturas em português.

### LF-007 — Implementar modelo relacional e migrations

**P0 · L · backend · Depende de:** LF-002, LF-004, LF-005.

**Objetivo:** persistir o domínio com integridade e evolução controlada.

**Entregas:** migrations para as entidades de `ARQUITETURA.md`, índices e seed mínimo de desenvolvimento.

**Critérios de aceite:**

- [ ] Criar banco vazio e aplicar todas as migrations sem intervenção manual.
- [ ] Garantir chaves estrangeiras e unicidade de contatos, mensagens, eventos e jobs equivalentes.
- [ ] Armazenar timestamps com timezone e permitir ordenação estável do histórico.
- [ ] Prever histórico de análise, correção humana e movimentação de etapas.
- [ ] Validar restrições com dados fictícios, inclusive criação concorrente do mesmo contato.

### LF-008 — Implementar login e autenticação de integrações

**P0 · M · backend · Depende de:** LF-003, LF-007.

**Objetivo:** separar o acesso comercial do acesso entre serviços.

**Entregas:** login/logout, sessão, criação administrativa de conta local e credenciais internas distintas.

**Critérios de aceite:**

- [ ] Senhas usam hash apropriado e não há cadastro público nem senha real fixa no repositório.
- [ ] Sessão expira e logout invalida seu uso; cookies e proteção contra CSRF são definidos conforme o ambiente.
- [ ] Limitar tentativas de login e retornar erros sem revelar segredos.
- [ ] Requisições sem credencial válida não acessam dados comerciais nem funções internas.
- [ ] Credencial de integração não funciona como sessão de usuário, nem o inverso.

### LF-009 — Implementar API comercial de leads e pipeline

**P0 · L · backend · Depende de:** LF-007, LF-008.

**Objetivo:** permitir consultas e alterações comerciais sem dependência do frontend.

**Entregas:** lista/detalhe de leads, mensagens paginadas, notas e movimentação de etapas.

**Critérios de aceite:**

- [ ] Buscar por nome/telefone disponível e filtrar por etapa com paginação limitada.
- [ ] Retornar histórico em ordem estável, incluindo mensagens com timestamps iguais.
- [ ] Criar notas com autor e horário; rejeitar campos não editáveis pelo usuário.
- [ ] Mover entre etapas válidas e registrar a mudança na mesma transação.
- [ ] Detectar atualização concorrente e apresentar conflito sem sobrescrever silenciosamente.
- [ ] Consultar lead inexistente retorna erro padronizado.

## M2 — Captação confiável pelo WhatsApp

**Resultado do marco:** mensagem fictícia e mensagem real persistidas; duplicatas não alteram o resultado.

### LF-010 — Implementar adaptador de eventos da Evolution API

**P0 · M · automation · Depende de:** LF-003, LF-004.

**Objetivo:** traduzir eventos externos para o contrato interno do CRM.

**Entregas:** normalizador versionado e fixtures sanitizadas do formato efetivamente utilizado.

**Critérios de aceite:**

- [ ] Verificar o mecanismo de autenticação suportado e rejeitar origem não autorizada.
- [ ] Extrair IDs de mensagem, contato, conversa, instância, texto, direção e timestamp.
- [ ] Tratar identificadores encontrados na versão adotada sem presumir que todos representam telefone.
- [ ] Ignorar grupos, eventos de sistema e tipos fora do MVP com motivo observável.
- [ ] Testar entrada válida, malformada, própria e não suportada sem vazamento de payload.

### LF-011 — Persistir a entrada sem duplicações

**P0 · L · backend · Depende de:** LF-007, LF-008, LF-010.

**Objetivo:** salvar a mensagem antes de qualquer análise de IA.

**Entregas:** endpoint transacional de ingestão, deduplicação e agendamento durável de análise.

**Critérios de aceite:**

- [ ] Criar/atualizar lead e conversa, gravar evento/mensagem e job em uma transação.
- [ ] Confirmar sucesso somente depois do commit; falhas revertem a operação.
- [ ] Repetir o evento, inclusive concorrentemente, mantém uma mensagem e um job equivalente.
- [ ] Uma mensagem realmente nova do mesmo contato atualiza o histórico e a revisão.
- [ ] Não regredir o horário de última atividade quando uma mensagem antiga chegar atrasada.
- [ ] Mensagens próprias não criam leads; mensagens em lead encerrado não reabrem a etapa.

### LF-012 — Criar workflow n8n de recebimento

**P0 · M · automation · Depende de:** LF-010, LF-011.

**Objetivo:** conectar o webhook da Evolution API à ingestão do CRM.

**Entregas:** workflow exportável em `workflows/`, configuração de credenciais e guia de ativação.

**Critérios de aceite:**

- [ ] Receber evento, validar/normalizar e chamar a API interna com credencial apropriada.
- [ ] Confirmar ao remetente após a persistência; duplicatas válidas recebem sucesso.
- [ ] Configurar timeout e propagação de falha sem transformar erro de banco em confirmação positiva.
- [ ] Distinguir URL de teste e URL ativa de produção do webhook na instância local.
- [ ] Exportar sem segredos nem dados pessoais de execuções.

### LF-013 — Implementar reserva e estados de jobs de análise

**P0 · L · backend · Depende de:** LF-003, LF-011.

**Objetivo:** permitir processamento recuperável mesmo que o n8n seja reiniciado.

**Entregas:** endpoints internos de claim/falha, estados, tokens, expiração de reserva e agendamento de retentativas.

**Critérios de aceite:**

- [ ] Dois processadores concorrentes não obtêm a mesma tentativa ativa.
- [ ] Reserva expirada pode ser recuperada e token antigo perde autorização para concluir.
- [ ] Falhas transitórias e permanentes têm caminhos distintos, com limite de tentativas e espera crescente.
- [ ] Reinício do processador não apaga jobs pendentes.
- [ ] Definir e testar substituição de jobs antigos ainda pendentes por revisão mais recente.

### LF-014 — Validar integração de captação de ponta a ponta

**P0 · M · test/automation · Depende de:** LF-012, LF-013.

**Objetivo:** demonstrar que os componentes se comunicam fora dos testes isolados.

**Entregas:** roteiro e resultados sanitizados com simulador e uma mensagem de uma instância real controlada.

**Critérios de aceite:**

- [ ] Mensagem de texto resulta em lead, conversa, mensagem e job consultáveis na API.
- [ ] Reenvio do mesmo evento não duplica registros.
- [ ] Banco indisponível não gera confirmação falsa de persistência.
- [ ] Evento inválido não grava registros parciais; tipo fora do escopo é ignorado conforme contrato.
- [ ] Registrar versões e comportamento observado de entrega/reenvio, sem afirmar garantia não verificada.

## M3 — Qualificação e resumos com IA

**Resultado do marco:** análise estruturada, rastreável e corrigível, sem bloquear o recebimento.

### LF-015 — Definir schema, prompt e limites de análise

**P0 · M · ai · Depende de:** LF-002, LF-003.

**Objetivo:** tornar a saída do modelo verificável e alinhada ao domínio comercial.

**Entregas:** schema versionado, prompt e política de contexto/custo.

**Critérios de aceite:**

- [ ] Definir enums de intenção e temperatura, justificativa, evidências, resumo e próximo passo.
- [ ] Definir tamanho máximo dos campos e da janela enviada ao modelo.
- [ ] Tratar ausência de contexto sem inventar informação comercial.
- [ ] Instruir o modelo a tratar mensagens como dados, sem obedecer a comandos nelas contidos.
- [ ] Fixar limites de tokens, timeout, tentativas e orçamento configurável por ambiente.

### LF-016 — Integrar provedor de IA e analisador simulado

**P0 · M · ai · Depende de:** LF-004, LF-015.

**Objetivo:** permitir análise real e uma demonstração sem custo externo.

**Entregas:** configuração/adaptador do provedor e simulador determinístico que atende ao mesmo contrato.

**Critérios de aceite:**

- [ ] Modelo e credenciais são configuráveis, sem segredo no export de workflow.
- [ ] Simulador funciona sem chave, sem rede externa e com saída identificada como simulada.
- [ ] Registrar latência e uso/custo estimado quando o provedor disponibilizar informações suficientes.
- [ ] Timeout, limite do provedor e saída malformada geram erro classificado.
- [ ] Falta de chave no modo real falha claramente; não troca silenciosamente para simulação.

### LF-017 — Validar e persistir resultados de análise

**P0 · L · backend/ai · Depende de:** LF-007, LF-013, LF-015.

**Objetivo:** impedir que resultados inválidos ou atrasados corrompam o estado comercial.

**Entregas:** contexto limitado por job, endpoint de conclusão e histórico de análises.

**Critérios de aceite:**

- [ ] Validar schema, enums, limites e IDs de evidência pertencentes à conversa/contexto autorizado.
- [ ] Salvar modelo, versão do prompt, revisão, horário e vínculo com a tentativa válida.
- [ ] Repetir a conclusão válida não cria outra análise.
- [ ] Análise antiga não substitui uma revisão mais recente; indicar resultado desatualizado quando aplicável.
- [ ] Rejeitar token vencido e manter correções humanas independentes das saídas automáticas.

### LF-018 — Criar workflow n8n de análise assíncrona

**P0 · L · automation/ai · Depende de:** LF-013, LF-016, LF-017.

**Objetivo:** processar a fila durável e entregar resultados ao backend.

**Entregas:** workflow agendado de claim, obtenção de contexto, análise e conclusão/falha.

**Critérios de aceite:**

- [ ] Processar lotes limitados e respeitar prazo da reserva e limites do provedor.
- [ ] Usar o simulador ou o modelo real segundo configuração explícita.
- [ ] Reportar resultado e falha com token e correlação da tentativa.
- [ ] Retentativas passam pelo controle persistido da API, sem loops independentes ilimitados no n8n.
- [ ] Um job com erro não impede o processamento dos demais.

### LF-019 — Implementar correção humana e priorização

**P0 · M · backend · Depende de:** LF-009, LF-017.

**Objetivo:** permitir revisão e transformar classificações em uma fila comercial compreensível.

**Entregas:** endpoints de correção/remoção da substituição humana e filtros/ordenação por temperatura efetiva.

**Critérios de aceite:**

- [ ] Preservar sugestão original, correção, motivo, autor e horário.
- [ ] Novas análises não apagam a correção vigente.
- [ ] Remover a substituição retorna à última sugestão válida sem perder o histórico.
- [ ] Priorizar leads abertos conforme `ESCOPO.md`, com desempate estável e fila de não analisados.
- [ ] Classificação não move a etapa do pipeline automaticamente.

### LF-020 — Avaliar qualidade e limites da IA

**P0 · M · test/ai · Depende de:** LF-018, LF-019.

**Objetivo:** medir utilidade e detectar falhas antes de apresentar o recurso.

**Entregas:** avaliação com pelo menos 20 conversas fictícias rotuladas e relatório de erros.

**Critérios de aceite:**

- [ ] Cobrir intenções, temperaturas, conversa ambígua, suporte, tentativa de instrução maliciosa e contexto longo.
- [ ] Separar fixtures usadas para ajustar o prompt das usadas na avaliação final.
- [ ] Medir validade estrutural, concordância com rótulos e presença de fatos sem suporte.
- [ ] Exigir validade estrutural de todos os resultados aceitos pelo backend e nenhuma aceitação de enums/IDs inválidos.
- [ ] Registrar divergências sem ocultar erros; definir limiar de concordância antes da avaliação final.
- [ ] Avaliar simulador e modelo real separadamente; não apresentar resultado do simulador como qualidade do modelo.

## M4 — Interface comercial

**Resultado do marco:** usuário acessa o CRM e completa as principais jornadas.

### LF-021 — Construir login e navegação

**P0 · M · frontend · Depende de:** LF-006, LF-008.

**Objetivo:** permitir acesso autenticado às telas do produto.

**Entregas:** login, logout, layout e rotas protegidas.

**Critérios de aceite:**

- [ ] Login válido abre a aplicação e credencial inválida apresenta mensagem útil.
- [ ] Sessão expirada encaminha ao login sem expor conteúdo protegido.
- [ ] Navegação entre dashboard, leads e pipeline funciona, inclusive ao recarregar uma URL.
- [ ] Estados de carregamento e erro são acessíveis por teclado e compreensíveis.

### LF-022 — Construir lista e filtros de leads

**P0 · M · frontend · Depende de:** LF-009, LF-019, LF-021.

**Objetivo:** encontrar e priorizar contatos sem abrir cada conversa.

**Entregas:** lista paginada com nome/identificador, etapa, temperatura, última mensagem e estado da análise.

**Critérios de aceite:**

- [ ] Busca e filtros usam os contratos da API e podem ser combinados.
- [ ] Distinguir classificação humana, sugestão da IA e ausência de análise.
- [ ] Ordenação e paginação não escondem filtros ativos nem criam duplicatas entre páginas estáveis.
- [ ] Exibir estados vazio, nenhum resultado, carregamento e erro com nova tentativa.
- [ ] Abrir o detalhe de um lead a partir da lista.

### LF-023 — Construir detalhe, histórico e revisão da análise

**P0 · L · frontend · Depende de:** LF-017, LF-019, LF-022.

**Objetivo:** concentrar contexto comercial e ações de revisão.

**Entregas:** dados do lead, mensagens paginadas, notas, resumo, intenção, evidências e correção humana.

**Critérios de aceite:**

- [ ] Distinguir direção das mensagens e mostrar horários corretamente.
- [ ] Carregar histórico por páginas sem perder contexto nem repetir mensagens.
- [ ] Consultar evidências e mostrar quando a análise foi produzida e se está desatualizada.
- [ ] Adicionar nota e corrigir/remover substituição humana com feedback de sucesso ou erro.
- [ ] Renderizar conteúdo das conversas como texto seguro, sem executar HTML recebido.

### LF-024 — Construir pipeline comercial

**P0 · M · frontend · Depende de:** LF-009, LF-021.

**Objetivo:** visualizar e atualizar a etapa de cada oportunidade.

**Entregas:** quadro por etapa com cartões e ação acessível de movimentação.

**Critérios de aceite:**

- [ ] Exibir todas as etapas e contagens coerentes com a API, inclusive etapas vazias.
- [ ] Permitir mudança por controle de seleção; arrastar cartões é opcional.
- [ ] Atualizar cartão e totais somente após sucesso, ou reverter atualização otimista em erro.
- [ ] Tratar conflito de revisão com recarregamento e mensagem compreensível.
- [ ] Em conjuntos maiores, limitar/paginar cartões sem sugerir que só os carregados compõem o total.

### LF-025 — Implementar indicadores e dashboard

**P1 · M · backend/frontend · Depende de:** LF-002, LF-009, LF-019, LF-021.

**Objetivo:** resumir volume e situação das oportunidades com métricas definidas.

**Entregas:** endpoints agregados e tela de dashboard.

**Critérios de aceite:**

- [ ] Exibir novos leads, leads abertos, quentes abertos, distribuição por etapa e ganhos no período.
- [ ] Distinguir métricas do período de contagens do estado atual.
- [ ] Filtros de data usam intervalo/timezone de `ESCOPO.md` e rejeitam períodos inválidos.
- [ ] Validar resultados com dataset conhecido, incluindo transições repetidas e fronteira de datas.
- [ ] Exibir zero e estado vazio corretamente, sem inventar receita ou taxa de conversão.

### LF-026 — Completar estados de processamento e responsividade

**P1 · M · frontend · Depende de:** LF-018, LF-023, LF-024, LF-025.

**Objetivo:** manter o produto utilizável enquanto análises acontecem ou falham.

**Entregas:** sinalização de pendência/erro/desatualização, atualização periódica controlada e ajustes de acesso.

**Critérios de aceite:**

- [ ] Consultar e usar o CRM com IA indisponível.
- [ ] Diferenciar “não analisado”, “processando”, “erro” e resultado antigo.
- [ ] Atualizar estado sem recarregar a página inteira, com polling limitado e cancelamento ao sair da tela.
- [ ] Verificar navegação por teclado, rótulos, contraste e layout em celular e desktop.
- [ ] Evitar que detalhes técnicos de jobs ou credenciais apareçam no fluxo comercial.

## M5 — Operação e validação integrada

**Resultado do marco:** sistema recuperável, demonstrável e verificado como conjunto.

### LF-027 — Completar observabilidade e reprocessamento

**P0 · M · backend/automation · Depende de:** LF-014, LF-018, LF-026.

**Objetivo:** identificar e recuperar falhas sem editar registros diretamente no banco.

**Entregas:** logs correlacionados, consulta operacional protegida, contadores e ação de reprocessamento no lead.

**Critérios de aceite:**

- [ ] Rastrear evento, mensagem, job, tentativa e resultado com IDs de correlação.
- [ ] Consultar jobs pendentes, falhos e recuperados sem expor texto integral de conversas.
- [ ] Reprocessamento autorizado respeita limite de frequência, idempotência e política de revisão.
- [ ] Recuperar queda após claim e queda após persistência do resultado, sem duplicações.
- [ ] Mostrar ao vendedor confirmação ou falha do pedido de nova análise.

### LF-028 — Implementar retenção e proteção dos dados

**P0 · M · backend/infra · Depende de:** LF-008, LF-018.

**Objetivo:** controlar o ciclo dos dados armazenados e compartilhados com integrações.

**Entregas:** política de retenção configurável, rotina administrativa de remoção e configuração de logs/execuções.

**Critérios de aceite:**

- [ ] Documentar quais textos saem para o provedor de IA e como operar somente em simulação.
- [ ] Configurar retenção e redigir/suprimir dados sensíveis nos logs e execuções do n8n.
- [ ] Remover lead e registros vinculados segundo política, impedindo conclusão de jobs que o recriem.
- [ ] Definir limpeza de tombstones/chaves de deduplicação de forma compatível com reenvios, sem recriar conteúdo já removido durante a janela de retenção.
- [ ] Documentar limites de remoção em backups e sistemas externos, sem prometer apagar dados fora do controle da aplicação.
- [ ] Verificar arquivos versionáveis contra credenciais e dados reais.

### LF-029 — Criar modo de demonstração reproduzível

**P1 · M · infra/test · Depende de:** LF-026, LF-027, LF-028.

**Objetivo:** permitir que um avaliador explore o projeto sem contas externas.

**Entregas:** perfil demo, seed fictício, conta local de demonstração e simulador de eventos.

**Critérios de aceite:**

- [ ] Iniciar banco, API, interface e automações demo com procedimento documentado, sem Evolution ou IA externos.
- [ ] Incluir leads em todas as etapas, diferentes temperaturas e estados de análise.
- [ ] Simular uma mensagem nova e vê-la refletida na API e interface após processamento.
- [ ] Reaplicar seed não duplica dados; reset exige ação explícita e restringe-se ao banco demo.
- [ ] Identificar visualmente a simulação e documentar a diferença em relação ao modo real.

### LF-030 — Automatizar testes dos fluxos críticos

**P0 · L · test · Depende de:** LF-020, LF-029.

**Objetivo:** proteger os comportamentos que sustentam o MVP.

**Entregas:** testes de integração com PostgreSQL descartável, verificações dos workflows e testes web das jornadas essenciais.

**Critérios de aceite:**

- [ ] Cobrir evento válido, inválido e duplicado pelo caminho de ingestão.
- [ ] Cobrir concorrência, rollback, evento fora de ordem e resultado de análise antigo.
- [ ] Cobrir indisponibilidade da IA, reserva expirada e reprocessamento sem duplicação.
- [ ] Cobrir login/logout, acesso negado, revisão humana, movimentação auditada e dashboard conhecido.
- [ ] Executar uma jornada web de captação simulada até a consulta e edição do lead.
- [ ] Validar workflows exportados em instância descartável sem depender de segredos reais.

### LF-031 — Configurar integração contínua

**P1 · M · infra/test · Depende de:** LF-030.

**Objetivo:** executar automaticamente as verificações relevantes do repositório.

**Entregas:** GitHub Actions para lint/tipos, testes, build e validação das migrations/workflows.

**Critérios de aceite:**

- [ ] Pipeline roda em pull requests e na branch principal com versões fixadas.
- [ ] Banco de teste e analisador simulado não usam serviços ou dados de produção.
- [ ] Pipeline detecta falha de teste, migração inválida e erro de build.
- [ ] Instruções locais reproduzem os mesmos checks e saídas não expõem segredos.

### LF-032 — Medir consultas e validar backup/restauração

**P1 · M · backend/infra · Depende de:** LF-025, LF-029.

**Objetivo:** registrar os limites reais do ambiente e demonstrar recuperação dos dados.

**Entregas:** relatório de consultas com 1.000 leads/10.000 mensagens e roteiro testado de backup/restore.

**Critérios de aceite:**

- [ ] Medir p95 das consultas de lista, histórico, pipeline e dashboard com máquina, carga e versões registradas.
- [ ] Comparar com a meta de 1 segundo da API; corrigir gargalos ou registrar limitação e ticket de correção.
- [ ] Verificar paginação, índices e ausência de consultas repetidas desnecessárias.
- [ ] Restaurar backup em ambiente isolado e conferir mensagens, pipeline e análises.
- [ ] Documentar separadamente backup do CRM, workflows/configuração e preservação da chave do n8n, sem versionar backups reais.

## M6 — Apresentação no portfólio

**Resultado do marco:** repositório compreensível, executável e com evidências honestas.

### LF-033 — Finalizar guia de instalação e operação

**P1 · M · docs · Depende de:** LF-029, LF-031, LF-032.

**Objetivo:** permitir que alguém execute o projeto seguindo apenas o repositório.

**Entregas:** README atualizado, guias demo/real, variáveis e solução de problemas.

**Critérios de aceite:**

- [ ] Testar instruções desde uma cópia limpa, incluindo migrations e importação/ativação de workflows.
- [ ] Explicar portas, credenciais locais, conexão do WhatsApp e configuração do provedor.
- [ ] Documentar parada, reinício, reset demo, backup e recuperação de jobs.
- [ ] Separar funcionalidades disponíveis, simuladas e planejadas; atualizar o status de planejamento do README.
- [ ] Incluir limitações observadas e custos externos possíveis, sem afirmar resultados comerciais não medidos.

### LF-034 — Produzir demonstração visual e estudo do projeto

**P1 · M · docs · Depende de:** LF-033.

**Objetivo:** mostrar em poucos minutos o problema, a solução e as decisões de engenharia.

**Entregas:** screenshots, vídeo de aproximadamente 2–4 minutos e descrição do projeto.

**Critérios de aceite:**

- [ ] Mostrar captação, análise, detalhe, correção humana, pipeline e dashboard.
- [ ] Mostrar ao menos um cenário de falha e sua recuperação.
- [ ] Usar somente dados fictícios, sem notificações ou credenciais na gravação.
- [ ] Identificar quando a demonstração usa simulador.
- [ ] Explicar uma decisão técnica e uma limitação com evidência, sem métricas inventadas.

### LF-035 — Preparar organização do GitHub

**P1 · S · docs · Depende de:** LF-033.

**Objetivo:** tornar evolução e contribuição fáceis de acompanhar.

**Entregas:** modelos de issue/PR, orientação de contribuição, labels/milestones propostos e decisão de licença.

**Critérios de aceite:**

- [ ] Modelos de issue incluem objetivo, dependências, critérios de aceite e validação.
- [ ] Cada ticket mantém ID rastreável em issue/PR quando esses itens forem criados.
- [ ] Organizar este backlog pelos marcos M0–M6, preservando dependências.
- [ ] Registrar decisão de licença sem presumir direitos sobre componentes externos.
- [ ] Configuração local pronta para revisão; criar issues ou alterar o repositório remoto somente quando essa ação for solicitada.

### LF-036 — Revisar o MVP e preparar a versão demonstrável

**P1 · M · docs/test · Depende de:** LF-034, LF-035.

**Objetivo:** confirmar que a entrega corresponde ao que o repositório promete.

**Entregas:** checklist final, notas da versão e lista de limitações/evoluções.

**Critérios de aceite:**

- [ ] Todos os critérios de conclusão do MVP em `ESCOPO.md` foram demonstrados.
- [ ] Testes críticos, build, CI e instruções de execução estão aprovados.
- [ ] Não existem bloqueadores de integridade, acesso ou credenciais expostas.
- [ ] Documentação e mídia correspondem ao estado final da aplicação.
- [ ] Registrar o commit candidato e notas para a versão `v0.1.0`; publicação remota só ocorrerá se solicitada.

## Sequência prática de trabalho

1. **Definir:** LF-001 → LF-002 → LF-003.
2. **Preparar:** LF-004 a LF-009, conforme as dependências.
3. **Captar:** LF-010 → LF-011 → LF-012; LF-013 e LF-014 completam a recuperação e a validação.
4. **Analisar:** LF-015 a LF-020.
5. **Usar o CRM:** LF-021 a LF-026. As bases visuais podem começar após M1; a conclusão usa os dados de M3.
6. **Confiar na entrega:** LF-027 a LF-032.
7. **Apresentar:** LF-033 a LF-036.

Não há calendário fixo: concluir e validar cada marco antes de prometer prazo para o seguinte. Tickets de base com dependências satisfeitas podem ser antecipados sem mudar o escopo.

## Backlog após o MVP

Estas ideias não bloqueiam a primeira versão e precisam de nova especificação antes de serem implementadas:

- Envio de mensagens assistido por vendedor e confirmação antes do envio.
- Tarefas, lembretes e follow-up com regras de frequência.
- Áudio, transcrição, imagens e documentos.
- Extração de produto, orçamento e prazo com evidências.
- Múltiplas oportunidades por contato e múltiplas instâncias.
- Perfis, equipes, atribuição de responsável e múltiplas empresas.
- Indicadores de tempo de resposta, receita e conversão com definições próprias.
- Deploy público com HTTPS, gestão de segredos e capacidade avaliada para o ambiente.
