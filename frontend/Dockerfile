# syntax=docker/dockerfile:1.7
FROM node:22-alpine AS builder

WORKDIR /app
COPY package.json package-lock.json ./
# Кэш-маунт: при смене lock-файла пакеты не качаются заново.
RUN --mount=type=cache,target=/root/.npm \
    npm ci

# ARG после npm ci: смена VITE_API_URL не переустанавливает зависимости.
ARG VITE_API_URL=/api/v1
ENV VITE_API_URL=$VITE_API_URL

COPY . .
RUN --mount=type=cache,target=/app/node_modules/.vite \
    npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
