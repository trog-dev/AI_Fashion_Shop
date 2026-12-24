FROM node:22-alpine AS build
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --include=optional
COPY frontend/ .
RUN npm run build
FROM caddy:2-alpine
COPY --from=build /web/dist /srv
COPY deployment/Caddyfile /etc/caddy/Caddyfile
