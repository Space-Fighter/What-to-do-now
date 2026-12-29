FROM python:3.13-slim
WORKDIR /server
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# The small model that turns texts into numbers for the search. The sum proves that it is the right file.
ADD --checksum=sha256:913d7300ceae3b2dbc2c50d1de4baacab4be7b9380491c27fab7418616a16ec3 \
    https://chroma-onnx-models.s3.amazonaws.com/all-MiniLM-L6-v2/onnx.tar.gz /tmp/model.tar.gz
RUN mkdir -p /models/all-MiniLM-L6-v2 \
    && tar -xzf /tmp/model.tar.gz -C /models/all-MiniLM-L6-v2 --strip-components=1 --no-same-owner \
    && rm /tmp/model.tar.gz && chmod -R a+rX /models
COPY src src
COPY scripts scripts
COPY migrations migrations
COPY alembic.ini .
USER nobody
# Only Caddy can reach this port, so its word about the caller's address is trusted.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-access-log"]
