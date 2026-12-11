FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SG_HOME=/data
WORKDIR /srv
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m submit && mkdir -p /data /spool && chown submit:submit /data /spool
COPY backend/ backend/
COPY rules/ rules/
COPY templates/ templates/

FROM base AS worker
RUN apt-get update && apt-get install -y --no-install-recommends texlive-latex-extra texlive-fonts-recommended && rm -rf /var/lib/apt/lists/*
ENV SG_TEX_WORKER=1
USER submit
CMD ["python","-m","backend.worker"]

FROM base AS web
COPY --from=ui /ui/dist/ frontend/dist/
USER submit
EXPOSE 8765
HEALTHCHECK --interval=15s --timeout=4s --retries=6 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/health',timeout=3).read()"]
CMD ["python","-m","uvicorn","backend.api:app","--host","0.0.0.0","--port","8765","--no-proxy-headers"]
