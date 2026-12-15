# ============================================================
# Estágio 1 (builder): instala as dependências com o Poetry
# ============================================================
FROM python:3.13-slim AS builder

ENV POETRY_VERSION=2.5.3 \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1 \
    PIP_NO_CACHE_DIR=1

RUN pip install "poetry==$POETRY_VERSION"

WORKDIR /app

# Copia SÓ os arquivos de dependências primeiro (aproveita o cache do Docker)
COPY pyproject.toml poetry.lock ./

# Instala só as dependências de produção (sem ruff/coverage)
RUN poetry install --only main --no-root

# ============================================================
# Estágio 2 (final): imagem enxuta, só com o necessário
# ============================================================
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Usuário sem privilégios de administrador
RUN useradd --create-home --uid 1000 appuser

# Traz o ambiente virtual pronto do estágio anterior
COPY --from=builder /app/.venv /app/.venv

# Copia o código da aplicação
COPY --chown=appuser:appuser . .

# Junta os arquivos de visual (CSS/JS) na pasta staticfiles
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput

USER appuser

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]