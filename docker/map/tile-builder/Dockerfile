FROM ubuntu:22.04

# 1. 安装 Tippecanoe 编译依赖和常用工具。
# 2. 这里不内置业务代码，只提供一个纯构建工具容器。
RUN apt-get update && apt-get install -y \
    build-essential \
    ca-certificates \
    git \
    curl \
    jq \
    python3 \
    python3-pip \
    sqlite3 \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# 1. 使用 GitHub 源码压缩包替代 git clone，降低 TLS 中断导致的构建失败概率。
# 2. curl 开启重试，网络抖动时会自动重试几次。
# 3. 安装完成后清理临时文件，减小镜像体积。
RUN curl -L --retry 5 --retry-delay 5 --retry-connrefused \
    https://codeload.github.com/felt/tippecanoe/tar.gz/refs/heads/master \
    -o /tmp/tippecanoe.tar.gz \
    && mkdir -p /tmp/tippecanoe \
    && tar -xzf /tmp/tippecanoe.tar.gz -C /tmp/tippecanoe --strip-components=1 \
    && cd /tmp/tippecanoe \
    && make -j"$(nproc)" \
    && make install \
    && rm -rf /tmp/tippecanoe /tmp/tippecanoe.tar.gz

WORKDIR /workspace

CMD ["tippecanoe", "--version"]
d