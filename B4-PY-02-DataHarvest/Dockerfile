FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends chromium && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common common
COPY B4-PY-02 B4-PY-02
RUN useradd -m -u 10001 capstone && chown -R capstone /app
USER capstone
ENV PYTHONPATH=/app:/app/B4-PY-02 CHROMIUM_PATH=/usr/bin/chromium PYTHONUNBUFFERED=1
