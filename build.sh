#!/usr/bin/env bash
# roda no render a cada deploy. para no primeiro erro.
set -o errexit

pip install -r requirements.txt

# gera o css do tailwind (static/css/app.css nao vai para o git)
npm ci
npm run build:css

python manage.py collectstatic --no-input
python manage.py migrate --no-input

# desafios e simuladores sao conteudo fixo da plataforma (as chaves primarias evitam duplicar)
python manage.py loaddata fixtures/desafios_pre_trilha.json fixtures/desafios_trilha.json fixtures/simuladores.json
