FROM python:3.13-slim
WORKDIR /server
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src src
COPY scripts scripts
COPY migrations migrations
COPY alembic.ini .
USER nobody
# Only Caddy can reach this port, so its word about the caller's address is trusted.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-access-log"]
