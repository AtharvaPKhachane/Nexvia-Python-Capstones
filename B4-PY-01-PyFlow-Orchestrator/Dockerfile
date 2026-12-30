FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common common
COPY B4-PY-01 B4-PY-01
RUN useradd -m -u 10001 capstone && chown -R capstone /app
USER capstone
ENV PYTHONPATH=/app:/app/B4-PY-01 PYTHONUNBUFFERED=1
