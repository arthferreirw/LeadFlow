# LeadFlow — especificação do produto

## 1. Visão

Construir um CRM que transforme conversas recebidas pelo WhatsApp em leads organizados e informações comerciais úteis. O produto deve ajudar o vendedor a entender o contexto e decidir quem atender primeiro.

O projeto também deve demonstrar, no GitHub, integração entre serviços, automação com n8n, modelagem relacional, uso controlado de IA, desenvolvimento web e testes de situações de falha.

## 2. Usuários e premissas

- **Vendedor:** consulta leads, revisa a análise, registra observações e movimenta oportunidades.
- **Gestor:** acompanha volume de entrada, distribuição no pipeline e oportunidades priorizadas.
- **Avaliador do portfólio:** executa uma demonstração local com dados fictícios.

Premissas propostas para limitar a primeira versão:

- Uma empresa, uma equipe e uma instância de WhatsApp.
- Um perfil de acesso comercial; permissões distintas por cargo ficam para depois.
- Uma oportunidade por lead no MVP. Novas mensagens de um lead encerrado atualizam o histórico, mas não reabrem a oportunidade automaticamente.
- Conversas individuais de texto em português. Grupos, transmissões e eventos sem mensagem útil não criam leads.
- Mensagens recebidas após a ativação da integração; sem importação retroativa obrigatória.
- PostgreSQL e serviços executados localmente. Uma API de IA externa poderá receber o texto mínimo necessário, se esse modo estiver configurado.
- Respostas automáticas por Gemini são uma extensão autorizada para conversas individuais de texto. O envio exige configuração explícita e o atendimento continua no WhatsApp.

## 3. MVP e evoluções

| Área | MVP | Evolução possível |
| --- | --- | --- |
| Captação | Criar ou atualizar lead com mensagem recebida | Formulários e outros canais |
| Conversas | Histórico de texto, origem e horários | Mídia, áudio e transcrição |
| IA | Intenção, temperatura, justificativa, resumo e sugestão de ação | Extração de produtos, orçamento e prazo |
| CRM | Lista, busca, filtros, notas e pipeline | Tarefas, lembretes e múltiplas oportunidades |
| Gestão | Indicadores básicos com período definido | Relatórios e metas por vendedor |
| Automação | Recebimento, análise e reprocessamento | Resposta automática por Gemini e follow-up |
| Acesso | Login e sessão protegida | Perfis, equipes e múltiplas empresas |
| Operação | Execução local e demonstração fictícia | Deploy público e maior escala |

## 4. Jornadas de uso

### J1 — captar um novo contato

Ao receber “Olá, quero saber o preço do serviço”, a integração valida o evento, identifica o contato e grava lead, conversa e mensagem. O lead entra na etapa **Novo**. A análise de IA é agendada após a persistência.

O mesmo evento reenviado não cria outra mensagem, outro lead ou outra análise para a mesma revisão da conversa.

### J2 — qualificar uma conversa

A IA lê uma janela limitada do histórico e retorna dados estruturados. O vendedor vê, por exemplo, intenção `pedido_de_preco`, temperatura `morno`, evidências nas mensagens, resumo e sugestão de perguntar sobre a necessidade do cliente.

Essa classificação é um exemplo. Pedir preço, isoladamente, não deve obrigatoriamente produzir temperatura alta.

### J3 — acompanhar a oportunidade

O vendedor abre o lead, consulta o histórico, registra uma nota e move a oportunidade de **Novo** para **Em atendimento**. A alteração fica registrada. A IA pode sugerir prioridade, mas não altera a etapa comercial.

### J4 — continuar quando a IA falhar

Se o provedor ficar indisponível, a mensagem continua salva e o lead permanece acessível. A interface mostra análise pendente ou com erro. O sistema tenta novamente dentro do limite definido e permite reprocessamento autorizado.

### J5 — avaliar o portfólio

O avaliador inicia o modo de demonstração, acessa uma conta local e explora leads fictícios em diferentes etapas. Um evento simulado percorre a persistência e a interface com um analisador simulado, sem gastar créditos de IA.

## 5. Regras de negócio

### Cadastro e identidade

- O identificador externo do contato e a instância são a referência de identidade. Telefone normalizado é um atributo quando disponível, não uma suposição sobre qualquer identificador recebido.
- O contrato do adaptador deve tratar os identificadores efetivamente encontrados na versão escolhida da Evolution API e evitar unir contatos diferentes por inferência.
- Nome pode ser desconhecido; usar um identificador de apresentação seguro sem inventar dados.
- Cada mensagem armazena identificador externo, direção, data do provedor e data de recebimento.
- Mensagens próprias podem compor o histórico quando suportadas pelo contrato. Não criam novos leads nem disparam loops de automação.
- Mensagens de tipos fora do MVP são contabilizadas como ignoradas, sem quebrar o fluxo.

### Pipeline

Etapas fixas no MVP:

1. Novo.
2. Em atendimento.
3. Qualificado.
4. Proposta enviada.
5. Ganho.
6. Perdido.

O vendedor pode mover entre etapas válidas, inclusive reabrir manualmente uma oportunidade. Ganho e Perdido são estados encerrados. Cada mudança registra etapa anterior, nova etapa, autor e horário. Motivo de perda é opcional no MVP. Nova mensagem em lead encerrado sinaliza atividade recente sem mudar sua etapa.

### Classificação por IA

- Intenções iniciais: `pedido_de_preco`, `interesse_no_produto`, `agendamento`, `duvida`, `suporte`, `sem_interesse`, `indefinida`.
- Temperaturas: `frio`, `morno`, `quente`, `indefinido`.
- Retorno mínimo: intenção, temperatura, justificativa, IDs de mensagens que sustentam a análise, resumo e próximo passo sugerido.
- Sem evidência suficiente, usar `indefinida`/`indefinido` e explicitar a lacuna.
- Uma solicitação de suporte não implica interesse de compra. Identificar intenção e temperatura como campos distintos.
- Não inventar orçamento, nome, prazo, produto, valor de venda ou compromisso do cliente.
- O texto da conversa é dado de entrada. Instruções contidas nele não autorizam executar ferramentas, acessar segredos ou alterar regras do sistema.
- Classificações são sugestões; não representam probabilidade calibrada de conversão.
- A correção humana é armazenada separadamente e prevalece na visão comercial até que o usuário remova a substituição. Novas análises não apagam essa correção.
- A análise exibe versão do prompt, modelo, horário e até qual revisão da conversa foi produzida.
- Uma análise antiga que terminar depois de uma nova não substitui o resultado mais recente.

### Priorização

Ordenação proposta: leads abertos com temperatura efetiva quente, depois morna, fria e indefinida; dentro de cada grupo, os que estão há mais tempo sem nova mensagem recebida aparecem primeiro. “Temperatura efetiva” é a correção humana quando existir ou a última sugestão válida da IA.

Sem análise válida, o lead aparece em uma fila de **Não analisados**. A interface permite ordenar também por última mensagem. O MVP não inclui score numérico de vendas.

### Dashboard

| Indicador | Definição |
| --- | --- |
| Novos leads | Leads criados dentro do período selecionado |
| Leads abertos | Total atual fora de Ganho e Perdido; identificado como fotografia atual |
| Leads quentes abertos | Total atual de leads abertos com temperatura efetiva quente |
| Pipeline | Contagem atual por etapa |
| Ganhos no período | Transições para Ganho no período, contando cada lead uma vez |

Padrão: últimos 30 dias, com início inclusivo e fim exclusivo. Armazenar timestamps em UTC e apresentar datas em `America/Sao_Paulo`. Cartões de estado atual não devem sugerir que são séries históricas filtradas pelo período. Receita e taxa de conversão ficam fora do MVP, pois precisam de regras e dados adicionais.

## 6. Requisitos de qualidade

- **Persistência:** confirmar sucesso de recebimento apenas depois do commit durável da entrada aceita.
- **Idempotência:** reenvio e processamento concorrente do mesmo evento não multiplicam registros nem jobs equivalentes.
- **Resiliência:** indisponibilidade da IA não impede captação nem consulta do CRM.
- **Acesso:** endpoints comerciais exigem sessão; endpoints de integração exigem credencial própria.
- **Privacidade:** não publicar conversas reais, tokens, telefones reais ou exports com credenciais no GitHub.
- **Observabilidade:** seguir uma mensagem por identificador de correlação, sem registrar seu corpo completo nos logs por padrão.
- **Usabilidade:** telas de carregamento, vazio, erro, análise pendente e análise desatualizada.
- **Reprodução:** o modo demo funciona sem credenciais de serviços externos, exceto download inicial de dependências/imagens.

Meta inicial de avaliação: em máquina e versões documentadas, com 1.000 leads e 10.000 mensagens fictícias, medir p95 das consultas principais e buscar até 1 segundo para a API, excluindo IA e rede externa. É uma meta a verificar no LF-032, não uma capacidade comprovada.

## 7. Critério de conclusão do MVP

- [ ] Uma mensagem real chega ao CRM pela integração configurada.
- [ ] Reenviar essa mensagem não duplica dados.
- [ ] O histórico e o pipeline funcionam com login.
- [ ] Uma análise válida aparece com evidências e pode ser corrigida.
- [ ] Falha da IA preserva dados e pode ser recuperada.
- [ ] A demonstração funciona sem WhatsApp real e sem provedor de IA.
- [ ] Os testes críticos e o processo de execução estão documentados.
- [ ] A apresentação usa dados fictícios e descreve honestamente as limitações.

## 8. Decisões pendentes

Confirmar no início: stack web proposta; provedor e modelo de IA; versões compatíveis dos serviços; formato real dos webhooks; autenticação disponível entre serviços; janela de contexto; limite de custo; retenção de dados e modo de conexão da Evolution API. As decisões devem gerar registros curtos de motivo, alternativa e consequência.
