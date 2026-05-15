# ========================================
# Stage 1: 使用 Node 构建静态资源
# ========================================
FROM node:18-alpine AS builder

WORKDIR /build

# 1. 先拷贝依赖文件并安装，利用 Docker 缓存加速
COPY package.json package-lock.json ./
RUN npm ci

# 2. 拷贝源码并构建
COPY . .
RUN npm run build

# ========================================
# Stage 2: 使用 Nginx 运行
# ========================================
FROM nginx:alpine

WORKDIR /app

# 从构建阶段拷贝静态资源
COPY --from=builder /build/dist /usr/share/nginx/html

# Nginx 配置模板（放入模板目录，容器启动时由 nginx entrypoint 自动 envsubst）
COPY nginx.conf /etc/nginx/templates/default.conf.template

EXPOSE 80
