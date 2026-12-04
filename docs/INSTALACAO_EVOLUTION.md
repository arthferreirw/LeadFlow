# Instalar Evolution API no LeadFlow

Este passo a passo adapta a seção **Docker Compose / Standalone** do [guia da Evolution API v2](https://github.com/evolution-foundation/docs-evolution/blob/main/v2/pt/install/docker.mdx) ao repositório LeadFlow. A seção **Docker Swarm** do guia é para vários servidores e não faz parte desta instalação local.

O `compose.yaml` inclui a Evolution API `v2.3.7` e o Redis. Esses serviços ficam no perfil opcional `evolution`; a API LeadFlow e o banco continuam funcionando sem ele. A imagem `atendai/evolution-api:v2.1.1` do exemplo enviado não está mais disponível no repositório indicado. O projeto [migrou a publicação da imagem para `evoapicloud/evolution-api`](https://github.com/evolution-foundation/docs-evolution/pull/19), e a tag `v2.3.7` está [listada no Docker Hub](https://hub.docker.com/r/evoapicloud/evolution-api/tags).

## 1. Conferir a chave

Uma chave aleatória `EVOLUTION_API_KEY` já foi adicionada ao `.env` local durante a preparação deste guia. Ela não aparece no arquivo `.env.example`. Se estiver configurando uma cópia nova do projeto, gere outra chave:

```bash
openssl rand -hex 32
```

Adicione no seu `.env` uma linha `EVOLUTION_API_KEY=`, seguida da chave gerada, somente se ela ainda não existir. Não envie essa chave no chat e não a publique no GitHub. O `.env` já está no `.gitignore`.

## 2. Criar um banco separado

O PostgreSQL já está rodando para o CRM. Crie o banco `evolution` na mesma instalação:

```bash
sudo docker compose exec db psql -U leadflow -d postgres -c 'CREATE DATABASE evolution'
```

Se sua variável `POSTGRES_USER` não for `leadflow`, substitua o nome no comando. Se o banco já existir, o PostgreSQL informará isso; não o recrie nem apague os dados.

## 3. Conferir a configuração e iniciar

```bash
sudo docker compose --profile evolution config --quiet
sudo docker compose --profile evolution up -d
sudo docker compose --profile evolution ps
```

O primeiro início pode demorar para baixar a imagem. Se a API não iniciar, veja os logs:

```bash
sudo docker compose --profile evolution logs --tail=100 evolution-api
```

## 4. Abrir a API

Visite [http://localhost:8080](http://localhost:8080) no navegador. A resposta exata depende da imagem da Evolution API; uma página vazia ou JSON não provam que uma instância WhatsApp foi conectada. Confirme também que o container está `Up` no comando `ps`.

O serviço está exposto apenas em `127.0.0.1`, para uso local. O volume `evolution_instances` preserva os dados da instância entre reinícios. Não execute `docker compose down -v`, pois isso remove os volumes de dados.

## 5. Próxima configuração

Depois de confirmar que a Evolution API abre, crie a instância `leadflow-teste` pela rota `POST /instance/create`. Para obter o QR Code da instância já criada sem imprimir tokens no terminal:

```bash
python3 scripts/evolution_connect.py
xdg-open /tmp/leadflow-qr.png
```

No WhatsApp do telefone de teste, abra **Configurações → Aparelhos conectados → Conectar aparelho** e escaneie o QR Code exibido no computador. O código expira; se isso acontecer, execute o script novamente. O arquivo temporário contém o QR Code e pode ser removido após a conexão com `rm /tmp/leadflow-qr.png`.

Ainda será necessário configurar o webhook para o n8n. Essa etapa depende de colocar o n8n na rede do projeto. O arquivo [`workflows/receive-message.json`](../workflows/receive-message.json) é um rascunho desativado, ainda sem validação na versão da Evolution API instalada.
