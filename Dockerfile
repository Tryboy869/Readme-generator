# syntax=docker/dockerfile:1

# ==============================================================================
# STAGE 1: Base avec outils système
# ==============================================================================
FROM python:3.11-slim AS base

# Installation dépendances système (une seule couche)
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        # Playwright dependencies
        libnss3 \
        libnspr4 \
        libatk1.0-0 \
        libatk-bridge2.0-0 \
        libcups2 \
        libdrm2 \
        libxkbcommon0 \
        libxcomposite1 \
        libxdamage1 \
        libxfixes3 \
        libxrandr2 \
        libgbm1 \
        libpango-1.0-0 \
        libcairo2 \
        libasound2 \
        libatspi2.0-0 \
        libxshmfence1 \
        # Utilitaires
        curl \
        wget \
        ca-certificates && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# ==============================================================================
# STAGE 2: Installation Python dependencies
# ==============================================================================
FROM base AS python-deps

WORKDIR /tmp

# Copier requirements pour cache Docker
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install \
        flask==3.0.0 \
        playwright==1.40.0 \
        pillow==10.1.0 \
        markdown==3.5.1

# Installer navigateur Chromium pour Playwright
RUN playwright install chromium && \
    playwright install-deps chromium

# ==============================================================================
# STAGE 3: Application finale
# ==============================================================================
FROM python-deps AS app

# Créer utilisateur non-root
RUN groupadd -r appgroup && \
    useradd -r -g appgroup -u 1000 appuser && \
    mkdir -p /app/cache && \
    chown -R appuser:appgroup /app

WORKDIR /app

# Copier application
COPY --chown=appuser:appgroup app.py .

# Copier Python packages depuis stage précédent
COPY --from=python-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=python-deps /usr/local/bin /usr/local/bin
COPY --from=python-deps /root/.cache/ms-playwright /root/.cache/ms-playwright

# Permissions cache
RUN chown -R appuser:appgroup /app/cache

# Utilisateur non-root
USER appuser

# Variables d'environnement
ENV PYTHONUNBUFFERED=1 \
    PORT=5000 \
    PLAYWRIGHT_BROWSERS_PATH=/root/.cache/ms-playwright

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

EXPOSE 5000

# Commande de démarrage
CMD ["python", "app.py"]
