FROM python:3.12.9 AS base


ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1

# TZ Europe/Moscow
RUN ln -snf /usr/share/zoneinfo/Europe/Moscow /etc/localtime && echo "Europe/Moscow" > /etc/timezone

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential curl && \
    rm -rf /var/lib/apt/lists/* && \
    pip install --no-cache-dir --upgrade pip wheel uv

COPY pyproject.toml uv.lock ./
RUN uv pip install -r pyproject.toml --system

COPY src/ /app/src

EXPOSE 8000

FROM base AS run
COPY scripts/run app/scripts/run
RUN chmod +x app/scripts/run
CMD ["app/scripts/run"]

FROM base AS run_parsers
COPY scripts/run_parsers app/scripts/run_parsers
RUN chmod +x app/scripts/run_parsers
CMD ["app/scripts/run_parsers"]

FROM base AS test
RUN uv pip install -r pyproject.toml --group test --system
COPY tests/ /app/tests/
CMD ["pytest"]

FROM base AS migrations
CMD ["alembic", "upgrade", "head"]
