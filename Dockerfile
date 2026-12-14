# Demo service image. Hardened basics Checkov/Trivy check for:
# pinned base image (no :latest), non-root user, healthcheck, no secrets.
FROM python:3.13-alpine3.23

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

COPY app/main.py ./main.py

# Patch OS packages at build time so the image scan is not failed by CVEs
# fixed upstream since the base image was published, and drop the package
# tooling the runtime does not need (pip/setuptools are a common source of
# fixable HIGH findings in Python base images).
RUN apk upgrade --no-cache \
    && python -m pip uninstall -y pip setuptools wheel \
    && addgroup -S app && adduser -S app -G app
USER app

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1

CMD ["python", "main.py"]
