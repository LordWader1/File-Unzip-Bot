FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Runtime dependency: 7zip provides `7z` for .z01/.zip multi-volume archives
RUN apt-get update \
    && apt-get install -y --no-install-recommends 7zip \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install compiler temporarily for C extensions (e.g. tgcrypto), then remove it
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && pip install --upgrade pip \
    && pip install -r requirements.txt \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

# Run as a non-root user (required by Heroku Container Runtime)
RUN useradd --create-home --shell /bin/bash botuser

COPY --chown=botuser:0 . .

# Ensure ephemeral runtime directories and session files are writable
# by botuser or any arbitrary non-root UID in group 0 assigned by Heroku
RUN mkdir -p downloads temp \
    && chgrp -R 0 /app \
    && chmod -R g=u /app

USER botuser

CMD ["python", "bot.py"]
