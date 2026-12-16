# Lacrei Saúde — API de Gerenciamento de Consultas

API RESTful para cadastro de pessoas profissionais da saúde e gerenciamento de consultas, desenvolvida como desafio técnico para o voluntariado de Back-end da Lacrei Saúde.

![CI](https://github.com/gabrielacarvalho/lacrei-api/actions/workflows/ci.yml/badge.svg)

## Sumário

- [Tecnologias](#tecnologias)
- [Funcionalidades](#funcionalidades)
- [Endpoints](#endpoints)
- [Como rodar localmente](#como-rodar-localmente)
- [Como rodar com Docker](#como-rodar-com-docker)
- [Testes e cobertura](#testes-e-cobertura)
- [Segurança](#segurança)
- [CI/CD](#cicd)
- [Deploy (proposta)](#deploy-proposta)
- [Rollback](#rollback)
- [Integração com Asaas (proposta)](#integração-com-asaas-proposta)
- [Decisões técnicas](#decisões-técnicas)
- [Erros encontrados e aprendizados](#erros-encontrados-e-aprendizados)
- [Melhorias futuras](#melhorias-futuras)
- [Uso de IA e Refatoração](#uso-de-ia-e-refatoração)

## Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.13 | Linguagem |
| Django 5.2 (LTS) + Django REST Framework | Framework web e API |
| PostgreSQL 17 | Banco de dados |
| Poetry | Gerenciamento de dependências |
| Docker + Docker Compose | Containerização |
| SimpleJWT | Autenticação |
| drf-spectacular | Documentação (Swagger / Redoc) |
| Ruff | Lint e formatação |
| coverage | Cobertura de testes |
| GitHub Actions | CI/CD |
| Gunicorn + WhiteNoise | Servidor de produção e arquivos estáticos |

## Funcionalidades

- CRUD completo de **pessoas profissionais da saúde** (nome social, profissão, endereço e contato)
- CRUD completo de **consultas**, vinculadas a uma pessoa profissional (chave estrangeira)
- **Busca de consultas pelo ID da pessoa profissional**, de duas formas
- Autenticação via **JWT**
- Respostas sempre em **JSON**
- Documentação interativa com **Swagger**

## Endpoints

Base: `/api/v1/`. Todos exigem `Authorization: Bearer <access_token>`, exceto os de autenticação.

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/token/` | Obtém os tokens `access` e `refresh` |
| POST | `/auth/token/refresh/` | Gera um novo `access` a partir do `refresh` |
| GET / POST | `/profissionais/` | Lista / cria profissionais |
| GET / PUT / PATCH / DELETE | `/profissionais/{id}/` | Detalha / edita / exclui |
| GET | `/profissionais/{id}/consultas/` | **Consultas de um profissional** |
| GET / POST | `/consultas/` | Lista / cria consultas |
| GET | `/consultas/?profissional={id}` | **Filtra consultas por profissional** |
| GET / PUT / PATCH / DELETE | `/consultas/{id}/` | Detalha / edita / exclui |

**Documentação interativa:**

- Swagger: `http://localhost:8000/api/docs/`
- Redoc: `http://localhost:8000/api/redoc/`
- Schema OpenAPI: `http://localhost:8000/api/schema/`

### Exemplo de uso

```bash
# 1. Obter o token
curl -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "sua-senha"}'

# 2. Usar o access token
curl http://localhost:8000/api/v1/profissionais/ \
  -H "Authorization: Bearer <access_token>"
```

## Como rodar localmente

**Pré-requisitos:** Python 3.13, Poetry 2.x e Docker (usado para o PostgreSQL).

```bash
# 1. Clonar o repositório
git clone https://github.com/gabrielacarvalho/lacrei-api.git
cd lacrei-api

# 2. Criar o .env a partir do modelo e preencher os valores
cp .env.example .env

# 3. Subir apenas o banco
docker compose up -d db

# 4. Instalar as dependências
poetry install

# 5. Criar as tabelas e um usuário
poetry run python manage.py migrate
poetry run python manage.py createsuperuser

# 6. Rodar o servidor
poetry run python manage.py runserver
```

Para gerar uma `DJANGO_SECRET_KEY` segura:

```bash
poetry run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

## Como rodar com Docker

Sobe a API e o banco com um único comando:

```bash
cp .env.example .env   # preencha os valores
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

A API fica disponível em `http://localhost:8000`. As migrações rodam automaticamente quando o container sobe.

```bash
docker compose logs -f web   # acompanhar os logs
docker compose down          # parar tudo
```

## Testes e cobertura

Os testes usam `APITestCase` e rodam em um banco PostgreSQL temporário, criado e apagado automaticamente (o banco precisa estar no ar).

```bash
# Rodar os testes
poetry run python manage.py test

# Rodar com cobertura
poetry run coverage run manage.py test
poetry run coverage report
```

**Resultado atual:** 32 testes, cobertura de **99%** (mínimo exigido: 70%, garantido pelo `fail_under = 70` no `pyproject.toml`).

O que é testado:

- CRUD completo de profissionais e consultas
- Busca de consultas por profissional (rota dedicada e filtro)
- Validações: campos obrigatórios, CEP inválido, e-mail duplicado, consulta no passado, horário duplicado, status inválido, profissional inexistente
- Sanitização (remoção de HTML, normalização de CEP, telefone, UF e e-mail)
- Tentativas de SQL Injection (no corpo e no filtro)
- Autenticação: sem token (401), token inválido (401), senha errada (401) e fluxo completo de login
- Regra de negócio: não é possível excluir profissional com consultas (409)

**Lint e formatação:**

```bash
poetry run ruff check .
poetry run ruff format .
```

## Segurança

| Requisito | Como foi atendido |
|---|---|
| Sanitização e validação | Serializers removem tags HTML (`strip_tags`), normalizam espaços, CEP, telefone, UF e e-mail **antes** da validação. Models com `RegexValidator`, `max_length`, `EmailField` e `choices` |
| SQL Injection | Uso exclusivo do ORM do Django (consultas parametrizadas). Filtro `?profissional=` convertido para inteiro antes da consulta. Coberto por testes |
| CORS | `django-cors-headers` com lista explícita de origens via `.env`. Nunca `CORS_ALLOW_ALL_ORIGINS` |
| Autenticação | JWT (SimpleJWT). `IsAuthenticated` como padrão global: toda rota nova já nasce protegida. Access token de 30 min e refresh de 1 dia |
| Logs | Middleware próprio registra método, rota, status, tempo de resposta e ID do usuário. Erros 500 registrados com traceback pelo logger `django.request`. Saída em stdout (padrão para containers) |
| Credenciais | `.env` no `.gitignore` e no `.dockerignore`. Apenas `.env.example` com placeholders é versionado. `SECRET_KEY` obrigatória via ambiente |
| Container | Imagem multi-stage e aplicação rodando com usuário sem privilégios (não root) |
| CI | `permissions: contents: read` (menor privilégio) |

Cabeçalhos de segurança do Django também estão ativos (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`).

### LGPD

- **Minimização de dados:** a consulta não armazena dados da pessoa paciente (nome, CPF, sintomas), pois o desafio não exige e dados de saúde são **dados sensíveis** pela LGPD.
- **Logs sem dados pessoais:** registram apenas o ID do usuário. Não registram corpo da requisição, query string nem cabeçalhos como `Authorization`.
- **Nome social:** o cadastro usa nome social, respeitando a identidade das pessoas profissionais.

## CI/CD

Pipeline em `.github/workflows/ci.yml`, executado a cada `push` e `pull request` na `main`:

```
Lint (Ruff) ──► Testes + cobertura (PostgreSQL) ──► Build da imagem Docker
```

1. **Lint:** `ruff check` e `ruff format --check`
2. **Testes:** PostgreSQL 17 como serviço do Actions; verifica migrações pendentes (`makemigrations --check`); roda os testes com cobertura mínima de 70%
3. **Build:** constrói a imagem Docker (com cache)

Cada etapa só roda se a anterior passar.

## Deploy (proposta)

O deploy não foi executado, para evitar custos (item opcional no desafio). A proposta para AWS:

| Componente | Serviço |
|---|---|
| Imagens Docker | Amazon ECR |
| Execução da API | Amazon ECS com Fargate |
| Banco de dados | Amazon RDS (PostgreSQL) |
| Segredos | AWS Secrets Manager |
| Logs | Amazon CloudWatch (coleta o stdout dos containers) |

**Ambientes:**

- **Staging:** deploy automático a cada merge na `main`, após o pipeline passar
- **Produção:** deploy da **mesma imagem** já validada em staging, com aprovação manual via *GitHub Environments*

**Fluxo:**

1. O pipeline publica a imagem no ECR com a tag do commit (`lacrei-api:<sha>`)
2. A autenticação do GitHub com a AWS é feita via **OIDC**, sem chaves de acesso fixas armazenadas no GitHub
3. O ECS atualiza o serviço para a nova imagem
4. As migrações rodam como uma tarefa separada antes de a nova versão receber tráfego
5. O load balancer só direciona tráfego para a nova versão após o health check passar

## Rollback

**1. Reverter pelo Git (para qualquer problema de código):**

```bash
git revert <sha-do-commit-com-problema>
git push
```

O pipeline roda novamente e o deploy publica a versão corrigida. O histórico é preservado (nada é apagado).

**2. Voltar para a imagem anterior (mais rápido, sem esperar build):**

Como cada imagem é marcada com o SHA do commit e nunca é sobrescrita, basta apontar o serviço do ECS para a tag da última versão estável. Isso pode ser feito por um workflow manual (`workflow_dispatch`) no GitHub Actions que recebe a tag como parâmetro.

**3. Blue/Green (proposta para produção):**

A nova versão (green) sobe ao lado da atual (blue). O tráfego só é transferido após os health checks. Se algo falhar, o tráfego volta para a blue imediatamente. O ECS oferece isso nativamente com o AWS CodeDeploy.

**Cuidado com o banco:** migrações devem ser **retrocompatíveis** (por exemplo, adicionar uma coluna em uma versão e só remover a antiga em uma versão posterior), para que a versão anterior do código continue funcionando caso seja necessário voltar.

## Integração com Asaas (proposta)

Proposta de arquitetura para cobrança de consultas com **split de pagamento** (parte do valor para a pessoa profissional e parte para a plataforma), com base na documentação pública do Asaas.

**Modelagem:**

- Novo model `Pagamento`, ligado a `Consulta`: valor, status, ID da cobrança no Asaas e data de confirmação
- Campo `asaas_wallet_id` em `Profissional`: identificador da carteira que recebe a parte do split

**Fluxo:**

```
1. Consulta agendada
2. API cria a cobrança no Asaas, com o split definido
   (ex.: 90% para a carteira da pessoa profissional, 10% para a Lacrei)
3. Paciente paga (Pix, boleto ou cartão)
4. Asaas chama um webhook da API: POST /api/v1/pagamentos/webhook/
5. API valida o token do webhook e atualiza o status do pagamento
6. Consulta é confirmada
```

**Cuidados:**

- A chave da API do Asaas fica no `.env` / Secrets Manager, nunca no código
- O webhook valida o token de autenticação enviado pelo Asaas e é **idempotente** (o mesmo evento recebido duas vezes não é processado em dobro)
- Desenvolvimento e testes no **ambiente sandbox** do Asaas
- Nos testes automatizados, as chamadas ao Asaas são substituídas por **mocks**, sem dependência de rede
- A comunicação com o Asaas fica isolada em um módulo próprio (`pagamentos/asaas_client.py`), facilitando trocar ou simular o provedor

## Decisões técnicas

- **Django 5.2 LTS:** o Poetry instalou o Django 6 por padrão, mas fixei a versão 5.2 para seguir a referência do desafio e por ser uma versão LTS, com suporte estendido.
- **Dois apps (`profissionais` e `consultas`):** separação de responsabilidades por domínio.
- **Endereço em campos separados** (logradouro, bairro, cidade, UF, CEP): permite validar o CEP e, no futuro, buscar profissionais por cidade.
- **`on_delete=PROTECT`:** impede apagar um profissional com consultas, preservando o histórico de atendimentos. A API responde `409 Conflict` com mensagem clara, em vez de um erro 500.
- **`UniqueConstraint` no banco:** impede duas consultas no mesmo horário para o mesmo profissional, mesmo que alguma validação de código falhe.
- **Consultas no passado:** bloqueadas apenas na criação. A edição é permitida (ex.: marcar como "realizada").
- **`select_related`:** evita o problema de consultas N+1 ao listar consultas com o nome do profissional.
- **Versionamento da API (`/api/v1/`):** permite evoluir sem quebrar integrações existentes.
- **PostgreSQL também no CI:** os testes rodam no mesmo banco usado em produção.
- **Logs em stdout:** padrão para containers; a plataforma (ex.: CloudWatch) coleta automaticamente.
- **Docker multi-stage com usuário não root:** imagem menor e mais segura.

## Erros encontrados e aprendizados

- **Python não encontrado no terminal:** o Python estava instalado, mas fora do PATH, e o Windows redirecionava para a Microsoft Store. Resolvido usando o launcher `py` e apontando o Poetry para o executável do Python 3.13.
- **Docker Desktop não instalava:** a instalação "per-user" não conseguia ativar o recurso *Virtual Machine Platform* do Windows. Resolvido com a instalação "all-users" e a instalação do WSL.
- **Arquivos criados na pasta errada:** o `Dockerfile` e o `.dockerignore` foram criados dentro de `consultas/`, porque a pasta estava selecionada no VS Code. Aprendi a conferir com `ls -la` e mover com `mv`.
- **Alterações não salvas:** a API continuava respondendo sem autenticação porque as mudanças do `settings.py` não tinham sido salvas. Aprendi a verificar o conteúdo real dos arquivos com `grep`.
- **Indentação no YAML:** o `docker-compose.yml` falhou por indentação incorreta.
- **Arquivos estáticos com 404 no container:** o Gunicorn não serve CSS/JS. Resolvido com WhiteNoise e `collectstatic` no build da imagem.
- **Token expirado:** confirmei na prática que o access token expira em 30 minutos.
- **Pipeline falhou na formatação:** o CI barrou um commit por formatação fora do padrão (`ruff format --check`). Corrigi e passei a rodar o Ruff antes de cada push.

## Melhorias futuras

- Paginação nas listagens
- *Rate limiting* (throttling), principalmente na rota de login
- Permissões por perfil (ex.: só administradores excluem profissionais)
- Logout com invalidação de token (blacklist do SimpleJWT)
- Busca de profissionais por cidade e profissão
- Deploy real em staging e produção
- Implementação da integração com o Asaas

## Uso de IA e Refatoração

Utilizei o **Claude** (Anthropic) como apoio durante todo o desafio, no formato de mentoria passo a passo: pedia explicações sobre cada conceito, recebia sugestões de código e executava, testava e revisava tudo no meu ambiente.

**Onde a IA foi usada:** configuração do ambiente (Python, Poetry, Docker, WSL), estrutura do projeto, models, serializers, views, testes, Dockerfile, pipeline de CI e rascunho deste README.

**Falhas e limitações da IA, e como corrigi:**

- **Versão do Django:** a dependência foi instalada sem fixar versão e veio o Django 6. Identificamos a divergência com o desafio e fixei o Django 5.2 LTS.
- **Instalação do Docker:** a IA recomendou a instalação "per-user", que falhou por exigir um recurso do Windows que só pode ser ativado com permissão de administrador. Refiz com "all-users".
- **Explicação incorreta sobre sanitização:** a IA afirmou inicialmente que o `strip_tags` removeria todo o conteúdo de `<script>...</script>`. Na verdade, ele remove as tags e mantém o texto interno (que deixa de ser executável). O teste de sanitização foi escrito com o comportamento correto.
- **Código fora do padrão do lint:** trechos sugeridos pela IA foram barrados pelo Ruff (linha acima de 100 caracteres e `raise` dentro de `except` sem `from None`, regra B904). Corrigi seguindo os apontamentos.
- **Instruções longas demais:** em alguns momentos, muitas etapas de uma vez fizeram alterações se perderem (arquivos não salvos ou criados no lugar errado). Passei a pedir um passo por vez e a validar cada etapa com comandos de verificação.

**Cuidados com LGPD:** não inseri dados pessoais reais nem credenciais de produção nos prompts. Todos os dados usados nos testes são fictícios, e os tokens que aparecem nos testes locais eram temporários (expiram em 30 minutos) e de ambiente de desenvolvimento.