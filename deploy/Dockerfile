FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt /tmp/requirements.txt
COPY deploy/wheels/ /tmp/wheels/

RUN pip install --no-index --find-links=/tmp/wheels -r /tmp/requirements.txt

COPY nexus/ /app/nexus/
COPY pyproject.toml /app/pyproject.toml

RUN useradd --system --no-create-home nexus \
    && chown -R nexus:nexus /app

USER nexus

ENV NEXUS_SEED_DEMO_USERS=0

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')"

CMD ["uvicorn", "nexus.main:app", "--host", "0.0.0.0", "--port", "8000"]
