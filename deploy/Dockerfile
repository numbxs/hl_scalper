# hl_scalper image (no keys inside). Build from the repo root:
#   docker build -f deploy/Dockerfile -t hl-scalper .
# Default command = recorder; docker-compose.yml also runs the paper trader and dashboard from it.
#   docker run -d --name hl-recorder --restart unless-stopped -v /srv/hl-data:/data hl-scalper
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
ENV HL_SCALPER_DATA_DIR=/data PYTHONUNBUFFERED=1
VOLUME ["/data"]
HEALTHCHECK --interval=60s --timeout=10s --start-period=120s \
  CMD python -m hl_scalper.live.health --data-dir /data > /dev/null || exit 1
CMD ["python", "-m", "hl_scalper.live.ws_recorder", "--data-dir", "/data"]
