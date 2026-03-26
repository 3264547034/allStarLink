# 链路数据爬虫 - Docker 部署指南

## 前置要求

- Docker已安装
- Docker Compose已安装（可选）

## 构建 Docker 镜像

在 `src` 目录下执行：

```bash
docker build -t neo4j-scraper .
```

## 运行容器

### 推荐方式：使用 Docker network

```bash
docker network create link-scraper-net
```

确保 MySQL、Redis、Neo4j 与爬虫容器加入同一个网络。

示例：

```bash
docker run -d --network link-scraper-net --name mysql57 mysql:5.7
docker run -d --network link-scraper-net --name redis-asl redis:7
docker run -d --network link-scraper-net --name neo4j neo4j:5
```

然后启动爬虫：

```bash
docker run -d \
  --name neo4j-scraper \
  --network link-scraper-net \
  -e MYSQL_HOST=mysql57 \
  -e REDIS_HOST=redis-asl \
  -e REDIS_PORT=6379 \
  -e NEO4J_URI=bolt://neo4j:7687 \
  -e ENABLED_MODULES=allstarlink,aredn \
  -e LOG_LEVEL=INFO \
  -e RATE_LIMIT=60 \
  -e REQUEST_DELAY_MAX=1 \
  -e REQUEST_DELAY_MIN=0.8 \
  -e COOLDOWN_429=30 \
  -e MAX_RETRIES=3 \
  -e RETRY_BACKOFF=2 \
  neo4j-scraper
```

说明：

- 不建议再使用 `--link`
- 必须显式传入 `REDIS_HOST`、`REDIS_PORT`、`MYSQL_HOST`、`NEO4J_URI`
- `ENABLED_MODULES` 决定当前启动哪些模块

### 方式2：使用 Docker Compose

在项目根目录创建 `docker-compose.yml` 文件：

```yaml
version: '3.8'

services:
  neo4j-scraper:
    build:
      context: ./src
      dockerfile: dockerfile
    container_name: neo4j-scraper
    restart: unless-stopped
    environment:
      - LOG_LEVEL=INFO
      - ENABLED_MODULES=allstarlink,aredn
      - MYSQL_HOST=mysql57
      - REDIS_HOST=redis-asl
      - REDIS_PORT=6379
      - NEO4J_URI=bolt://neo4j:7687
    volumes:
      - ./logs:/app/logs
    depends_on:
      - mysql57
      - redis-asl
      - neo4j

  mysql57:
    image: mysql:5.7

  redis-asl:
    image: redis:7

  neo4j:
    image: neo4j:5
```

然后运行：

```bash
docker-compose up -d
```

## 查看日志

```bash
docker logs -f neo4j-scraper
```

## 停止容器

```bash
docker stop neo4j-scraper
```

或使用Docker Compose：

```bash
docker-compose down
```

## 重启容器

```bash
docker restart neo4j-scraper
```

## 进入容器

```bash
docker exec -it neo4j-scraper /bin/bash
```

## 环境变量

可以通过以下环境变量配置程序：

### 日志配置
- `LOG_LEVEL`: 日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL），默认为INFO

### 通用运行参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `RATE_LIMIT` | 爬取速率（每分钟请求数） | 60 | 60 |
| `REQUEST_DELAY_MAX` | 请求最大间隔（秒） | 6.0 | 1.0 |
| `REQUEST_DELAY_MIN` | 请求最小间隔（秒） | 4.0 | 0.8 |
| `COOLDOWN_429` | 收到 429 时冷却时间（秒） | 60 | 30 |
| `MAX_RETRIES` | 网络异常最大重试次数 | 3 | 3 |
| `RETRY_BACKOFF` | 重试退避基数 | 2 | 2 |
| `ENABLED_MODULES` | 启用模块列表 | `allstarlink,aredn` | `aredn` |

### 数据库连接参数
| 参数 | 说明 | 示例 |
|------|------|------|
| `MYSQL_HOST` | MySQL 主机名 | `mysql57` |
| `REDIS_HOST` | Redis 主机名 | `redis-asl` |
| `REDIS_PORT` | Redis 端口 | `6379` |
| `NEO4J_URI` | Neo4j 连接串 | `bolt://neo4j:7687` |

### AREDN 相关参数
| 参数 | 说明 | 默认值 |
|------|------|--------|
| `AREDN_ENABLED` | 是否启用 AREDN 模块 | `true` |
| `AREDN_REQUEST_TIMEOUT_SECONDS` | AREDN 聚合接口请求超时 | `600` |
| `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS` | AREDN 任务失败冷却时间 | `5` |

说明：

- `RATE_LIMIT`、`REQUEST_DELAY_MIN`、`REQUEST_DELAY_MAX`、`COOLDOWN_429` 控制 AllStarLink 详细节点 API 调用策略
- `MAX_RETRIES` 与 `RETRY_BACKOFF` 控制 AllStarLink 和 AREDN 的网络重试策略
- 不建议在容器环境里继续使用旧的 `DELAY_MAX`、`DELAY_MIN`、`COOLDOWN` 命名

### 使用示例

#### 方式1：仅运行 AREDN
```bash
docker run -d \
  --name neo4j-scraper \
  --network link-scraper-net \
  -e ENABLED_MODULES=aredn \
  -e MYSQL_HOST=mysql57 \
  -e REDIS_HOST=redis-asl \
  -e REDIS_PORT=6379 \
  -e NEO4J_URI=bolt://neo4j:7687 \
  -e AREDN_REQUEST_TIMEOUT_SECONDS=600 \
  -e LOG_LEVEL=INFO \
  neo4j-scraper
```

#### 方式2：运行 AllStarLink + AREDN
```yaml
services:
  neo4j-scraper:
    build:
      context: ./src
      dockerfile: dockerfile
    container_name: neo4j-scraper
    restart: unless-stopped
    environment:
      - LOG_LEVEL=INFO
      - ENABLED_MODULES=allstarlink,aredn
      - RATE_LIMIT=60
      - REQUEST_DELAY_MAX=1
      - REQUEST_DELAY_MIN=0.8
      - COOLDOWN_429=30
      - MAX_RETRIES=3
      - RETRY_BACKOFF=2
      - MYSQL_HOST=mysql57
      - REDIS_HOST=redis-asl
      - REDIS_PORT=6379
      - NEO4J_URI=bolt://neo4j:7687
    volumes:
      - ./logs:/app/logs
```

#### 方式3：使用.env文件
创建`.env`文件：
```
LOG_LEVEL=INFO
RATE_LIMIT=60
REQUEST_DELAY_MAX=1
REQUEST_DELAY_MIN=0.8
COOLDOWN_429=30
MAX_RETRIES=3
RETRY_BACKOFF=2
ENABLED_MODULES=allstarlink,aredn
MYSQL_HOST=mysql57
REDIS_HOST=redis-asl
REDIS_PORT=6379
NEO4J_URI=bolt://neo4j:7687
```

在`docker-compose.yml`中引用：
```yaml
services:
  neo4j-scraper:
    env_file:
      - .env
```

### 参数调整建议

#### 低速爬取（避免限流）
```yaml
RATE_LIMIT=30
REQUEST_DELAY_MAX=2
REQUEST_DELAY_MIN=1.5
COOLDOWN_429=60
```

#### 高速爬取（测试环境）
```yaml
RATE_LIMIT=120
REQUEST_DELAY_MAX=0.5
REQUEST_DELAY_MIN=0.3
COOLDOWN_429=15
```

#### 标准配置（生产环境）
```yaml
RATE_LIMIT=60
REQUEST_DELAY_MAX=1
REQUEST_DELAY_MIN=0.8
COOLDOWN_429=30
```

## 注意事项

1. 确保 Redis、Neo4j 和 MySQL 服务可访问
2. 推荐使用 Docker network，不建议使用 `--link`
3. 显式传入数据库连接参数，避免 Docker 自动注入旧式环境变量污染
4. `ENABLED_MODULES` 可控制只启动 `allstarlink`、只启动 `aredn` 或同时启动
5. 生产环境建议使用 Docker Compose 进行管理
6. 定期检查日志文件，确保程序正常运行
