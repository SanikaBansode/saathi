# Saathi (MindCare) single container: FastAPI API + built React app on one port.
# Works for Render and any Docker host. Build frontend/dist first (`npm run build` in frontend/).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY scripts ./scripts
COPY frontend/dist ./frontend/dist

RUN mkdir -p /data
ENV DATABASE_URL=sqlite:////data/mindcare.db

EXPOSE 8000

# Secrets (JWT_SECRET, FERNET_KEY) are provided at runtime by the host.
# run_server.py creates tables, the 30 challenges and the demo user, then starts uvicorn.
CMD ["sh", "-c", "python scripts/run_server.py --host 0.0.0.0 --port ${PORT:-8000}"]
