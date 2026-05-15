# ========================================
# Stage 1: 使用 Maven 构建 JAR
# ========================================
FROM maven:3.8-openjdk-8 AS builder

WORKDIR /build

# 1. 先拷贝 pom.xml 并下载依赖，利用 Docker 缓存加速
COPY pom.xml .
RUN mvn dependency:go-offline -B

# 2. 拷贝源码并打包
COPY src ./src
RUN mvn clean package -DskipTests -B

# ========================================
# Stage 2: 使用精简 JRE 镜像运行
# ========================================
FROM eclipse-temurin:8-jre

WORKDIR /app

# 从构建阶段拷贝打包好的 JAR
COPY --from=builder /build/target/allstarlink-backend-0.1.0-SNAPSHOT.jar app.jar

# Spring Boot 默认内嵌容器端口
EXPOSE 8082

# 启动参数（数据库等外部配置通过环境变量覆盖）
ENTRYPOINT ["java", \
    "-Djava.security.egd=file:/dev/./urandom", \
    "-jar", "app.jar"]
