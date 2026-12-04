# Instalar n8n no LeadFlow

O `compose.yaml` inclui n8n `3.4.2` no perfil opcional `automation`. A [imagem está publicada no Docker Hub](https://hub.docker.com/r/n8nio/n8n/tags?ordering=last_updated). A configuração guarda workflows e a chave de criptografia em volume persistente. O banco comercial do LeadFlow continua no PostgreSQL; nesta etapa, os dados internos do n8n ficam no seu volume local.

**Atenção ao ambiente:** `http://localhost:5678` pertence ao container `pastasemttulo-n8n-1`, de outro projeto. O workflow importado ali não é o workflow do n8n do LeadFlow. Use somente `http://localhost:5679` nas etapas abaixo.

## Iniciar

Uma chave aleatória `N8N_ENCRYPTION_KEY` foi adicionada ao `.env` local na preparação deste guia. Em uma cópia nova, gere uma chave própria com `openssl rand -hex 32` e adicione a variável ao `.env`. Não envie a chave no chat nem a publique.

```bash
sudo docker compose --profile automation up -d
sudo docker compose --profile automation ps
```

Abra [http://localhost:5679](http://localhost:5679) e crie o usuário administrador local solicitado pelo n8n. A porta 5679 foi escolhida porque a porta 5678 já está ocupada pelo n8n de outro projeto. Dentro da rede Docker, o serviço LeadFlow continua acessível por `http://n8n:5678`. Use uma senha própria, diferente das chaves da Evolution e do LeadFlow. Este perfil é para desenvolvimento em localhost; a configuração de cookies precisa ser revista antes de exposição pública.

## Importar o workflow

No editor do n8n em **localhost:5679**, use a opção de importar arquivo e selecione [`workflows/receive-message.json`](../workflows/receive-message.json). O workflow deve continuar **desativado** durante o teste inicial. Vincule duas credenciais distintas:

| Nó | Tipo | Header Name | Value no `.env` |
| --- | --- | --- | --- |
| Receber evento | Webhook Header Auth | `X-LeadFlow-Webhook-Key` | `EVOLUTION_WEBHOOK_KEY` |
| Persistir no CRM | HTTP Request Header Auth | `X-Integration-Key` | `INTEGRATION_KEY` |

Não cole as chaves diretamente no JSON do workflow nem as envie no chat.
O painel de execução do nó Webhook pode mostrar o header recebido com a chave em texto. Ao compartilhar erros ou exemplos, remova o valor de `X-LeadFlow-Webhook-Key` e qualquer outro token antes de copiar a saída.

Depois da importação, valide no editor os nós, as versões, o corpo enviado ao CRM e a URL `http://api:8000/internal/messages`. O arquivo passou no teste estrutural, mas ainda não foi executado nesta versão do n8n.

Para um teste manual, use a URL de teste do nó Webhook e o evento fictício descrito em [`workflows/README.md`](../workflows/README.md). A API do LeadFlow deve retornar `created: true` na primeira tentativa e `created: false` na repetição. Só depois de validar esse fluxo e a autenticação do webhook configure a Evolution API para enviá-lo para `http://n8n:5678/webhook/leadflow-message` pela rede Docker.

O n8n e a Evolution API compartilham a rede criada pelo Compose. O endereço `localhost` dentro de um container aponta para o próprio container; por isso, entre serviços, use os nomes `api`, `n8n` e `evolution-api`.

## Conectar a Evolution API depois do teste fictício

1. No nó **Receber evento**, mude **Authentication** para **Header Auth** e crie uma credencial de Webhook. O nome do header é `X-LeadFlow-Webhook-Key`; o valor é `EVOLUTION_WEBHOOK_KEY` no `.env` local. Esta é uma chave própria para a entrega da Evolution, diferente das chaves de ambas as APIs. A [documentação do n8n](https://docs.n8n.io/integrations/builtin/credentials/webhook.md) descreve essa credencial.
2. Salve e **publique/ative** o workflow. Confira no nó de entrada que o método é POST e a URL de produção termina em `/webhook/leadflow-message`.
3. Rode `python3 scripts/configure_evolution_webhook.py` no terminal. O script configura a instância `leadflow-teste` para enviar somente `MESSAGES_UPSERT` para `http://n8n:5678/webhook/leadflow-message`, com o header secreto.
4. Envie uma mensagem de texto **de outro número** para o WhatsApp conectado. No n8n, abra **Executions** e verifique os quatro nós. A execução deve chegar ao nó **Confirmar recebimento**. Repetir o mesmo evento deve voltar com `created: false`.

O script configura um destino local entre containers. Ele não expõe a URL do webhook à internet. Antes de publicar o repositório, revise o workflow exportado para garantir que não contém credenciais ou conversas reais. Se o evento real tiver formato diferente da fixture, ajuste o nó **Normalizar mensagem** e guarde somente uma amostra sanitizada para teste.
