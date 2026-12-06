# Plataforma Jornada Código X

Trabalho prático de Programação Web (UFOP). A plataforma transforma a cartilha
"Primeiros Passos no Digital" da ONG Código X numa trilha interativa para meninas
que estão começando no computador.

Feito com Django 5.2, PostgreSQL 16 e Tailwind CSS v3, no padrão MVT (templates do
Django, sem front-end separado).

## O que a plataforma faz

| Para quem | O quê |
| --- | --- |
| Aluna | **Pré-Trilha** com 13 desafios-tutorial (passo a passo, Dica de ouro e botão "Concluí o desafio") |
| Aluna | **Trilha** com 7 desafios de construção num editor de telas parecido com o App Inventor, conferidos automaticamente |
| Aluna | **Simuladores** de atalhos do teclado e quiz das peças do computador |
| Aluna | **Pontos e medalhas** (Exploradora, Conectada, Mestre dos atalhos, Criadora de telas e Inventora) |
| Mentora | Painel da turma com o progresso de cada aluna e quem está parada há mais de 7 dias |
| Mentora | Dar ou tirar pontos com motivo, gerar senha nova para a aluna |
| Mentora | Avaliar candidaturas e criar a conta de quem foi aprovada |
| Público | Formulário de inscrição e consulta pelo protocolo |
| Admin | Django Admin para usuárias, turmas, vínculos e desafios |

## O que você precisa ter instalado

- [Python 3.12](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (roda o PostgreSQL)
- [Node.js 20 ou mais novo](https://nodejs.org/) (gera o CSS com o Tailwind e roda um dos testes)
- [Git](https://git-scm.com/)

## Instalação passo a passo

Os comandos abaixo funcionam no terminal do VS Code. Quando o comando for diferente
no Windows, as duas versões aparecem.

1. **Clone o repositório e entre na pasta**

   ```bash
   git clone <endereço-do-repositório>
   cd codigox
   ```

2. **Crie o arquivo `.env`** a partir do exemplo

   ```bash
   cp .env.example .env          # Linux e macOS
   copy .env.example .env        # Windows
   ```

   Abra o `.env` e troque o `SECRET_KEY` por qualquer frase longa.

3. **Suba o banco PostgreSQL** (o Docker Desktop precisa estar aberto)

   ```bash
   docker compose up -d
   docker compose ps             # espere aparecer "healthy"
   ```

   Se a porta 5432 já estiver em uso no seu computador, troque `DB_PORTA` no `.env`
   (por exemplo, para 5433) e troque a porta no `DATABASE_URL` também.

4. **Crie o ambiente virtual do Python e instale as dependências**

   ```bash
   python -m venv .venv
   source .venv/bin/activate     # Linux e macOS
   .venv\Scripts\activate        # Windows
   pip install -r requirements.txt
   ```

5. **Instale o Tailwind e gere o CSS**

   ```bash
   npm install
   npm run build:css
   ```

   Enquanto estiver mexendo nas telas, deixe `npm run watch:css` rodando num
   terminal separado.

6. **Crie as tabelas e uma conta de administração**

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

7. **Rode o servidor** e abra http://localhost:8000

   ```bash
   python manage.py runserver
   ```

   Criou uma pasta `templates/` nova dentro de um app? Pare e rode o servidor de novo:
   o Django só enxerga pastas novas de templates ao iniciar.

## Dados de exemplo

Carregue nesta ordem (cada arquivo usa o que veio antes):

```bash
python manage.py loaddata fixtures/desafios_pre_trilha.json fixtures/desafios_trilha.json fixtures/simuladores.json fixtures/turma_exemplo.json fixtures/demo.json
```

| Arquivo | O que tem |
| --- | --- |
| `desafios_pre_trilha.json` | Os 13 desafios-tutorial da cartilha |
| `desafios_trilha.json` | Os 7 desafios de construção, com os critérios |
| `simuladores.json` | Simulador de atalhos e quiz dos componentes |
| `turma_exemplo.json` | Turma Exemplo: 1 mentora e 6 alunas fictícias |
| `demo.json` | Progresso das alunas, uma segunda turma com outra mentora e candidaturas para avaliar |

**Todas as contas de exemplo usam a senha `codigox2026`** (só para teste local, nunca em produção):

| Perfil | E-mail | Para mostrar |
| --- | --- | --- |
| Mentora | `mentora@exemplo.org` | Turma Exemplo, alunas paradas, ajuste de pontos, candidaturas |
| Mentora | `mentora2@exemplo.org` | Turma Maratona (não enxerga a Turma Exemplo) |
| Aluna | `aluna1@exemplo.org` | Alice: Pré-Trilha completa, já na Trilha, com medalhas |
| Aluna | `aluna2@exemplo.org` até `aluna6@exemplo.org` | Alunas em pontos diferentes da jornada |

## Testes e verificação

Antes de cada pull request:

```bash
python manage.py makemigrations --check
python manage.py test
npm run build:css
```

Os três precisam passar. O GitHub Actions roda a mesma coisa em cada push e em cada
pull request, com um PostgreSQL 16 de verdade (o projeto não usa SQLite em nenhum
ambiente). O teste que compara os critérios do editor em Python e em JavaScript
precisa do Node; sem ele, aparece como "skipped".

Antes do deploy, confira também:

```bash
DEBUG=False SECRET_KEY=uma-chave-bem-longa-de-pelo-menos-cinquenta-caracteres-aleatorios python manage.py check --deploy
```

## Deploy no Render

O arquivo `render.yaml` descreve tudo: um serviço web (gunicorn) e um banco
PostgreSQL 16. O `build.sh` instala as dependências, gera o CSS, roda o
`collectstatic` e o `migrate` e carrega os desafios e os simuladores.

1. Crie uma conta em [render.com](https://render.com) e conecte o GitHub.
2. Clique em **New > Blueprint** e escolha este repositório (branch `main`).
3. O Render lê o `render.yaml` e cria o banco `codigox-db` e o serviço `codigox`.
   O `SECRET_KEY` é gerado sozinho; `DEBUG` fica `False`.
4. Espere o primeiro deploy terminar (aba **Logs**) e abra o endereço
   `https://codigox.onrender.com` (o nome pode mudar se já existir).
5. Crie a conta de administração pelo **Shell** do serviço no Render:

   ```bash
   python manage.py createsuperuser
   ```

6. Pelo `/admin/`, cadastre as mentoras e as turmas. Não carregue `turma_exemplo.json`
   nem `demo.json` em produção: eles têm senha conhecida.

Se o site abrir por outro endereço (domínio próprio), acrescente esse endereço em
`ALLOWED_HOSTS` e em `CSRF_TRUSTED_ORIGINS` nas variáveis de ambiente do Render.

## Estrutura

| Pasta | O que tem |
| --- | --- |
| `config/` | `settings.py`, `urls.py`, `wsgi.py` |
| `core/` | Layout comum e páginas de erro |
| `contas/` | `Usuaria`, login, logout, permissões por perfil e redefinir senha |
| `gestao/` | `Turma`, `TurmaUsuaria`, managers por mentora e painel da mentora |
| `trilha/` | `Desafio`, `Simulador`, `Progresso`, `Pontuacao`, painel da aluna e medalhas |
| `construtor/` | `TelaAluna` e o editor de telas |
| `inscricoes/` | `Candidatura`, formulário público e avaliação pela mentora |
| `templates/` | `base.html`, `components/` e páginas 403, 404 e 500 |
| `static/` | `src/input.css` (fonte do Tailwind), `css/construtor.css`, `js/` e `img/` |
| `fixtures/` | Dados iniciais e de demonstração |
| `docs/` | Decisões do projeto e roteiro da apresentação |

Regras de negócio ficam sempre em `services.py`; as views só chamam os services.
Comentários no código ficam em letras minúsculas e sem acento.

## Como contribuir

- Branch a partir de `develop`: `<tipo>/<issue>-<descricao>`, por exemplo
  `feat/14-concluir-desafio`.
- Commits no formato `<tipo>(<app>): <descrição no imperativo> (#<issue>)`, com os
  tipos `feat`, `fix`, `docs` ou `refactor`. Nunca "update", "ajustes" ou "wip".
- Pull request para `develop` com `Closes #<issue>` na descrição.

As decisões tomadas durante o projeto estão em [`docs/decisoes.md`](docs/decisoes.md)
e o roteiro da apresentação em [`docs/roteiro-apresentacao.md`](docs/roteiro-apresentacao.md).
