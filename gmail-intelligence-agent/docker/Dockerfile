# Thin wrapper around the official n8n Community Edition image.
# Persistence lives in Cloud SQL, not in the container filesystem.
FROM n8nio/n8n:3.7.5

USER root
RUN mkdir -p /home/node/.n8n && chown -R node:node /home/node/.n8n
USER node

ENV N8N_PORT=5678 \
    N8N_PROTOCOL=https \
    N8N_ENDPOINT_HEALTH=health \
    N8N_BLOCK_ENV_ACCESS_IN_NODE=false \
    GENERIC_TIMEZONE=America/Chicago \
    TZ=America/Chicago \
    DB_TYPE=postgresdb \
    EXECUTIONS_DATA_PRUNE=true \
    EXECUTIONS_DATA_MAX_AGE=168 \
    N8N_DIAGNOSTICS_ENABLED=false

EXPOSE 5678

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=5 \
  CMD wget -qO- http://127.0.0.1:5678/health || exit 1
