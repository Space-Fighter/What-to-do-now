FROM python:3.13-slim
WORKDIR /server
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src src
COPY scripts scripts
COPY migrations migrations
COPY alembic.ini .
USER nobody
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
