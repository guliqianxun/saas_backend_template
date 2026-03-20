### Stage 1 — Build Vue admin app
FROM node:22-alpine AS builder
WORKDIR /build
COPY frontend/admin/package.json frontend/admin/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend/admin/ ./
RUN npm run build

### Stage 2 — Serve with nginx
FROM nginx:alpine

# Remove default config
RUN rm /etc/nginx/conf.d/default.conf

# Copy custom nginx config
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf

# Copy static fallback pages
COPY static/ /usr/share/nginx/html/static/
COPY static/index.html /usr/share/nginx/html/index.html

# Copy built Vue admin app
COPY --from=builder /build/dist /usr/share/nginx/html/admin/

EXPOSE 80
