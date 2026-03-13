# Monitor de Passagens Aéreas - Imagem leve Python 3.11
FROM python:3.11-slim

# Evita que o Python escreva .pyc no disco e buffering de stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Instala dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY config.py .
COPY database.py .
COPY flight_search.py .
COPY telegram_notifier.py .
COPY main.py .
COPY flights_config.json .

# Diretório para dados (SQLite)
RUN mkdir -p /app/data

# Executa o monitor (roda indefinidamente com o scheduler)
CMD ["python", "-u", "main.py"]
