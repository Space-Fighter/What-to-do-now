# Everything in one container, for Render's free plan: 512 MB of memory and a tenth of a processor.
# The build runs from the top folder: docker build -f render/Dockerfile .
FROM python:3.13-slim
ARG CLAUDE_VERSION=2.1.358
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
# Two users, so that neither program can read the other one's secrets.
RUN useradd --create-home --uid 1000 runner && useradd --no-create-home --uid 1001 server
COPY server/requirements.txt /tmp/server.txt
COPY runner/requirements.txt /tmp/runner.txt
RUN pip install --no-cache-dir -r /tmp/server.txt -r /tmp/runner.txt
RUN curl -fsSL https://claude.ai/install.sh | bash -s "$CLAUDE_VERSION" \
    && cp -L /root/.local/bin/claude /usr/local/bin/claude && rm -rf /root/.local /root/.claude
ADD --checksum=sha256:913d7300ceae3b2dbc2c50d1de4baacab4be7b9380491c27fab7418616a16ec3 \
    https://chroma-onnx-models.s3.amazonaws.com/all-MiniLM-L6-v2/onnx.tar.gz /tmp/model.tar.gz
RUN mkdir -p /models/all-MiniLM-L6-v2 \
    && tar -xzf /tmp/model.tar.gz -C /models/all-MiniLM-L6-v2 --strip-components=1 --no-same-owner \
    && rm /tmp/model.tar.gz && chmod -R a+rX /models
COPY server /server
COPY runner/app.py /runner/app.py
COPY render/start.py /start.py
CMD ["python", "-u", "/start.py"]
