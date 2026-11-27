# ==========================================
# Stage 1: Build React Production Bundle
# ==========================================
FROM node:20-alpine AS builder

WORKDIR /app

ARG VITE_API_BASE_URL=/api
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# ==========================================
# Stage 2: Ultra-lightweight Nginx Runtime
# ==========================================
FROM nginx:1.27-alpine-slim AS runner

RUN rm -rf /usr/share/nginx/html/*

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Inject runtime API_BASE_URL into /usr/share/nginx/html/runtime-config.js at container start
RUN printf '#!/bin/sh\nset -e\nTARGET_URL="${API_BASE_URL:-${VITE_API_BASE_URL:-/api}}"\ncat <<EOF > /usr/share/nginx/html/runtime-config.js\nwindow.__RUNTIME_CONFIG__ = { API_BASE_URL: "${TARGET_URL}" };\nEOF\n' > /docker-entrypoint.d/99-runtime-config.sh && \
    chmod +x /docker-entrypoint.d/99-runtime-config.sh

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost/health || exit 1

CMD ["nginx", "-g", "daemon off;"]
