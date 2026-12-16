# Multi-Stage Hardened Dockerfile for Chaos Resilience Platform
# Author: Shruti Bawase

FROM python:3.13-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.13-slim AS runtime

LABEL org.opencontainers.image.title="chaos-resilience-platform" \
      org.opencontainers.image.description="Kubernetes Chaos Engineering, Blast-Radius Safety & Continuous GameDay SLO Resilience" \
      org.opencontainers.image.authors="Shruti Bawase <shrutibawase01@gmail.com>" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.source="https://github.com/shrutibawase/chaos-resilience-platform"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app" \
    CHAOS_PORT="9108"

RUN groupadd --gid 10001 chaos && \
    useradd --uid 10001 --gid chaos --shell /sbin/nologin --create-home chaos

WORKDIR /app

COPY --from=builder /install /usr/local
COPY --chown=chaos:chaos . /app

USER 10001:10001

EXPOSE 9108

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9108/healthz', timeout=3)"

CMD ["python", "-c", "import os; from chaos.metrics_exporter import serve_chaos_http; serve_chaos_http('0.0.0.0', int(os.environ.get('CHAOS_PORT', '9108'))).serve_forever()"]
