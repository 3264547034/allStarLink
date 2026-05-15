# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概览

AllStarLink 仪表盘后端服务，基于 Spring Boot 2.7.18 + MyBatis-Plus 3.5.7 构建，提供业余无线电节点网络数据的查询、统计和可视化接口。

**技术栈：**
- Java 8
- Spring Boot 2.7.18
- MyBatis-Plus 3.5.7（ORM）
- Spring Data Neo4j（图数据库）
- Spring Data Redis（缓存）
- Hutool 5.8.36（工具库）
- Lombok（代码生成）

**数据存储：**
- MySQL：ODS/DIM 层关系数据
- Neo4j：历史拓扑图数据
- Redis：缓存和状态管理
- ClickHouse：JDBC 动态查询支持

## 常用命令

### 构建与运行
```bash
# 编译打包
mvn clean package

# 跳过测试打包
mvn clean package -DskipTests

# 启动应用（开发模式）
mvn spring-boot:run

# 启动应用（生产模式，使用打包后的 jar）
java -jar target/allstarlink-backend-0.1.0-SNAPSHOT.jar
```

### 测试
```bash
# 运行全部测试
mvn test

# 运行单个测试类
mvn test -Dtest=MysqlJdbcQueryExecutorTest

# 运行单个测试方法
mvn test -Dtest=MysqlJdbcQueryExecutorTest#shouldAppendPaginationSqlAndParams
```

### 其他
```bash
# 查看依赖树
mvn dependency:tree

# 清理构建产物
mvn clean
```

**服务端口：** 8082  
**上下文路径：** /api  
**访问地址：** http://localhost:8082/api

## 代码架构

### 分层结构

```
com.allstarlink.dashboard/
├── framework/              # 通用基础设施层
│   ├── convention/         # 统一返回体（Result<T>, PageResponse）
│   ├── errorcode/          # 错误码定义（BaseErrorCode, ErrorCode）
│   ├── exception/          # 业务异常（BusinessException）
│   ├── web/                # 全局异常处理（GlobalExceptionHandler）
│   ├── cache/              # Redis 缓存封装（StringCacheService, RedisKeyManager）
│   └── database/           # MyBatis-Plus 自动填充（MyMetaObjectHandler）
├── integration/            # 中间件集成层
│   └── mysql/config/       # MyBatis-Plus 配置（MybatisConfiguration）
└── module/                 # 业务模块层（按领域垂直切分）
    ├── node/               # 节点查询（AllStarLink/AREDN/BrandMeister）
    ├── stats/              # 统计概览
    ├── map/                # 历史地图拓扑（Neo4j 图查询）
    ├── maptile/            # 地图瓦片构建与导出
    ├── metric/             # 指标查询（原子/派生/复合/SQL 指标）
    ├── meta/               # 元数据管理（数据库 schema 同步）
    └── dataSource/         # JDBC 动态数据源查询
```

### 模块内分层

每个业务模块遵循标准分层：
- `controller/` — REST 接口层
- `service/` — 业务逻辑层
- `dao/` — 数据访问层
  - `mapper/` — MyBatis Mapper 接口
  - `repository/` — 复杂查询封装（Neo4j、聚合查询）
- `model/` — 数据模型
  - `entity/` — 数据库实体（DO）
  - `request/` — 请求参数（DTO）
  - `response/` — 响应对象（VO）
  - `dto/` — 内部传输对象
- `enums/` — 枚举定义
- `support/` — 模块内工具类
- `converter/` — 对象转换器

## 核心设计模式

### 1. 统一返回值封装
所有 Controller 接口返回 `Result<T>`：
```java
@GetMapping("/list")
public Result<List<NodeVO>> list() {
    return Results.success(nodeService.list());
}
```

### 2. 策略模式 + 注册表
用于多数据源路由和多类型指标查询：

**地图数据源策略：**
- `MapSourceStrategy` 接口定义策略
- `AllStarLinkMapSourceStrategy`, `ArednMapSourceStrategy`, `BrandMeisterMapSourceStrategy` 实现
- `MapSourceStrategyRegistry` 注册表按 `MapSourceEnum` 路由

**指标查询策略：**
- `MetricQueryStrategy` 接口定义策略
- `AtomicMetricQueryStrategy`, `DerivedMetricQueryStrategy`, `CompositeMetricQueryStrategy`, `SqlMetricQueryStrategy` 实现
- `MetricQueryStrategyFactory` 工厂按 `MetricTypeEnum` 路由

**历史图查询策略：**
- `HistoryMapGraphQueryStrategy` 接口定义策略
- `AllStarLinkHistoryMapGraphQueryStrategy`, `ArednHistoryMapGraphQueryStrategy`, `BrandMeisterHistoryMapGraphQueryStrategy` 实现
- 通过 `HistoryMapGraphRepository` 按数据源路由

### 3. 工厂模式
**JDBC 执行器工厂：**
- `JdbcQueryExecutorFactory` 按 `EngineType` 返回对应执行器
- `MysqlJdbcQueryExecutor`, `ClickHouseJdbcQueryExecutor` 等实现

### 4. 模板方法模式
**抽象 JDBC 查询执行器：**
- `AbstractJdbcQueryExecutor` 定义查询流程模板
- 子类实现分页 SQL 拼接等差异化逻辑

**抽象历史图查询策略：**
- `AbstractHistoryMapGraphQueryStrategy` 定义通用查询逻辑
- 子类实现数据源特定的节点/边查询

### 5. 多级条件归并
**指标条件解析器（MetricConditionResolver）：**
按优先级归并三层条件：
1. 指标默认条件（`metric.defaultConditions`）
2. 卡片默认条件（`metricCard.defaultConditions`）
3. 运行时请求条件（`request.conditions`）

最终生成 `MetricResolvedQuery` 统一执行上下文。

## 配置管理

**配置文件：** `src/main/resources/application.yml`

**关键配置项：**
- `server.port` — 服务端口（8082）
- `server.servlet.context-path` — 上下文路径（/api）
- `spring.datasource` — MySQL 连接配置
- `spring.redis` — Redis 连接配置
- `spring.neo4j` — Neo4j 连接配置
- `mybatis.mapper-locations` — Mapper XML 路径（classpath*:mapper/**/*.xml）
- `mybatis.configuration.map-underscore-to-camel-case` — 下划线转驼峰（true）
- `framework.cache.redis.prefix` — Redis 键前缀（allstarlink:）
- `map-tile.*` — 地图瓦片构建配置
- `map.history.*` — 历史地图数据源配置

## 编码规范

### 通用规范
1. **遵循阿里巴巴 Java 开发手册（嵩山版）**
2. **RESTful 接口设计** — 使用标准 HTTP 方法和状态码
3. **统一返回值** — 所有接口返回 `Result<T>`，使用 `Results` 工具类构造
4. **统一异常处理** — 业务异常抛出 `BusinessException`，由 `GlobalExceptionHandler` 统一捕获

### 注释规范
1. **类和接口必须写 JavaDoc**：
```java
/**
 * 指标查询服务。
 *
 * @author Melody
 */
public interface MetricQueryService {
    // ...
}
```

2. **公共方法必须写 JavaDoc**（描述、参数、返回值）：
```java
/**
 * 根据数据源枚举获取策略。
 *
 * @param source 数据源枚举
 * @return 数据源策略
 */
public MapSourceStrategy getRequiredStrategy(MapSourceEnum source) {
    // ...
}
```

3. **方法体内多步骤逻辑按代码段添加分点注释**：
```java
@Override
public QueryResult executeMetric(MetricExecuteRequest request) {
    // 1. 先加载指标定义并归并运行时条件，形成统一执行上下文。
    MetricDO metric = getAvailableMetric(request.getMetricId());
    MetricResolvedQuery resolvedQuery = metricConditionResolver.resolveForMetric(metric, request);

    // 2. 再按指标类型路由到对应策略执行具体查询逻辑。
    return metricQueryStrategyFactory.getStrategy(MetricTypeEnum.fromCode(metric.getType())).execute(metric, resolvedQuery);
}
```

### 代码组织
1. **职责分离** — 不要跨模块扩散实现，公共能力抽取到 `framework/` 或模块内 `support/`
2. **优先复用** — 通用处理逻辑抽取为公共方法，避免重复代码
3. **新增代码放入职责对应目录** — 遵循现有分层结构

## 数据库访问

### MyBatis-Plus
- **Mapper 接口** — 继承 `BaseMapper<T>`，自动获得 CRUD 方法
- **Mapper XML** — 放在 `src/main/resources/mapper/` 下，按模块分子目录
- **实体类** — 使用 `@TableName` 指定表名，`@TableId` 指定主键
- **自动填充** — `create_time`, `update_time` 由 `MyMetaObjectHandler` 自动填充

### Neo4j
- **Repository** — 使用 `Neo4jClient` 执行 Cypher 查询
- **实体映射** — 手动映射查询结果到 DO 对象
- **连接池配置** — 见 `application.yml` 中 `spring.neo4j.pool`

### Redis
- **缓存服务** — 使用 `StringCacheService` 接口
- **键管理** — 使用 `RedisKeyManager` 生成带前缀的键
- **连接池配置** — 见 `application.yml` 中 `spring.redis.lettuce.pool`

## 测试

### 单元测试
- 使用 JUnit 5 + Mockito
- 测试类命名：`{ClassName}Test`
- 测试方法命名：`should{ExpectedBehavior}When{Condition}`

### 集成测试
- 使用 `@SpringBootTest` 启动完整上下文
- 使用 H2 内存数据库（已配置为 runtime 依赖）

## 关键模块说明

### metric 模块（指标查询）
支持四种指标类型：
- **原子指标（ATOMIC）** — 直接查询单个数据源
- **派生指标（DERIVED）** — 基于原子指标计算
- **复合指标（COMPOSITE）** — 组合多个指标
- **SQL 指标（SQL）** — 执行自定义 SQL

**查询流程：**
1. 加载指标定义（`MetricDO`）
2. 归并条件（`MetricConditionResolver`）
3. 路由到策略（`MetricQueryStrategyFactory`）
4. 执行查询返回结果（`QueryResult`）

### dataSource 模块（JDBC 动态查询）
支持多种数据库引擎的动态 SQL 查询：
- **执行器工厂** — `JdbcQueryExecutorFactory` 按 `EngineType` 路由
- **SQL 安全校验** — `SqlSafetyValidator` 防止 SQL 注入
- **分页支持** — 各执行器实现数据库特定的分页 SQL

### map 模块（历史地图拓扑）
从 Neo4j 查询历史拓扑图数据：
- **批次管理** — 按 `batchNo` 查询历史快照
- **视口查询** — 按地理边界查询节点和边
- **Top 节点** — 按连接数排序返回热点节点
- **策略路由** — 按数据源（AllStarLink/AREDN/BrandMeister）路由到不同查询策略

### maptile 模块（地图瓦片构建）
生成 Mapbox Vector Tiles（MVT）：
- **GeoJSON 导出** — 从 MySQL/Neo4j 导出节点和边数据
- **瓦片构建** — 调用外部 `tile-builder` 工具生成 MVT
- **定时任务** — `MapTileScheduleJob` 定时触发构建

### meta 模块（元数据管理）
同步数据库 schema 元数据：
- **Schema 快照** — 读取 MySQL `information_schema` 获取表结构
- **增量同步** — 对比现有元数据，增量更新
- **字段元数据** — 存储字段名、类型、注释等信息

## 注意事项

1. **配置文件包含敏感信息** — 不要提交到公共仓库
2. **MyBatis Mapper XML 路径** — 使用 `classpath*:mapper/**/*.xml` 支持多模块
3. **Neo4j 自动配置已禁用** — 使用手动配置的 `Neo4jClient`
4. **Redis 公网连接** — 已配置 `shutdown-timeout` 解决连接重置问题
5. **日志级别** — 模块层默认 DEBUG，生产环境建议改为 INFO
