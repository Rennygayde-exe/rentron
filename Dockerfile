FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RENTRON_APP_DIR=/app \
    RENTRON_STATE_DIR=/state

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg gnupg libopus0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p defaults /state \
    && mv data defaults/data \
    && useradd --create-home --uid 10001 rentron \
    && chown -R rentron:rentron /app /state

USER rentron
WORKDIR /state
CMD ["python", "/app/deploy/entrypoint.py"]
