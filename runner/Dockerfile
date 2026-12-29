FROM python:3.13-slim
# One fixed version, so an update can't surprise me. It needs no Node: this is one program.
ARG CLAUDE_VERSION=2.1.358
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 1000 runner
WORKDIR /runner
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN curl -fsSL https://claude.ai/install.sh | bash -s "$CLAUDE_VERSION" \
    && cp -L /root/.local/bin/claude /usr/local/bin/claude && rm -rf /root/.local /root/.claude
COPY app.py .
USER runner
ENV DISABLE_AUTOUPDATER=1
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "9000", "--no-access-log"]
