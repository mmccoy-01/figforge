FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FIGFORGE_STORAGE_MODE=portable

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py ./
COPY figforge ./figforge
RUN mkdir -p /app/data/assets && useradd --system --uid 10001 figforge \
    && chown -R figforge /app/data
USER figforge

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=4)"

CMD ["shiny", "run", "--host", "0.0.0.0", "--port", "8000", "app.py"]
