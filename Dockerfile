# Etapa 1: build de dependências
FROM python:3.11-slim AS builder

# Diretório de trabalho
WORKDIR /app

# Copia apenas requirements primeiro (melhor uso de cache)
COPY requirements.txt .

# Instala dependências de build (certifi + polars precisam de gcc)
RUN apt-get update && apt-get install -y --no-install-recommends gcc && \
    pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    apt-get remove -y gcc && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

# Etapa 2: imagem final
FROM python:3.11-slim

WORKDIR /app

# Copia dependências já instaladas do builder
COPY --from=builder /usr/local/lib/python3.11 /usr/local/lib/python3.11
COPY --from=builder /usr/local/bin /usr/local/bin

# Copia código-fonte
COPY . .

# Define variáveis padrão (podem ser sobrescritas via Secrets)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HUBSPOT_TOKEN="" \
    PORT=8000

# Expõe a porta usada pelo FastAPI
EXPOSE 8000

# Comando padrão
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
