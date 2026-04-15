# AGENTS.md

本文档用于说明 `D:\Tools\code\allStarLink` 仓库的当前项目结构、关键文件索引、技术栈与编码规范。

## 1. 仓库概览

当前仓库包含以下主要目录：

```text
allStarLink/
|- allstarlink-backend/
|- allstarlink-frontend/
|- allstarlink-dashboard/
|- py_scraper/
|- doc/
|- resource/
|- context/
|- debug_page.html
|- temp_nodes.json
|- .gitignore
|- AGENTS.md
```

目录说明：

1. `allstarlink-backend/`
   当前重构中的后端项目。
2. `allstarlink-frontend/`
   当前前端项目。
3. `allstarlink-dashboard/`
   旧版仪表盘项目，内部包含独立前后端。
4. `py_scraper/`
   数据采集、同步与图数据写入项目。
5. `doc/`
   需求、设计、接口与重构相关文档目录。
6. `resource/`
   数据库初始化脚本等共享资源目录。
7. `context/`
   上下文资料目录。
8. `debug_page.html`
   调试页面文件。
9. `temp_nodes.json`
   临时节点数据文件。

## 2. 项目结构与文件索引

### 2.1 当前后端项目 `allstarlink-backend`

目录结构：

```text
allstarlink-backend/
|- pom.xml
|- .gitignore
|- src/
   |- main/
      |- java/com/allstarlink/dashboard/
      |  |- domain/
      |  |- framework/
      |  |- integration/
      |  |- AllStarLinkDashboardApplication.java
      |- resources/
         |- application.yml
```

主要目录说明：

1. `src/main/java/com/allstarlink/dashboard/domain/`
   按业务域拆分的应用代码，当前包含 `node`、`map`、`stats`、`datasource`、`ops` 等模块。
2. `src/main/java/com/allstarlink/dashboard/framework/`
   通用基础层，当前包含返回体约定、异常处理、Web 配置、数据库元数据处理、缓存基础封装等。
3. `src/main/java/com/allstarlink/dashboard/integration/`
   中间件与外部基础设施接入层，当前已包含 MySQL 相关配置。
4. `src/main/resources/application.yml`
   Spring Boot 主配置文件。
5. `pom.xml`
   Maven 依赖与构建配置文件。

关键文件索引：

1. `allstarlink-backend/pom.xml`
   后端依赖声明。
2. `allstarlink-backend/src/main/resources/application.yml`
   数据源、中间件与应用配置。
3. `allstarlink-backend/src/main/java/com/allstarlink/dashboard/AllStarLinkDashboardApplication.java`
   后端启动入口。
4. `allstarlink-backend/src/main/java/com/allstarlink/dashboard/domain/node/controller/NodeController.java`
   节点基础查询模块接口入口。
5. `allstarlink-backend/src/main/java/com/allstarlink/dashboard/framework/cache/`
   Redis 基础封装目录。
6. `allstarlink-backend/src/main/java/com/allstarlink/dashboard/integration/mysql/config/MybatisConfiguration.java`
   MyBatis 与 MyBatis-Plus 配置。

### 2.2 当前前端项目 `allstarlink-frontend`

目录结构：

```text
allstarlink-frontend/
|- package.json
|- package-lock.json
|- vite.config.js
|- vite-server.js
|- index.html
|- test.html
|- src/
   |- api/
   |- components/
   |- composables/
   |- router/
   |- store/
   |- stores/
   |- styles/
   |- utils/
   |- views/
   |- App.vue
   |- main.js
```

主要目录说明：

1. `src/api/`
   前端接口调用封装。
2. `src/components/`
   页面组件与地图、统计、表格相关组件。
3. `src/composables/`
   Vue 组合式逻辑复用目录。
4. `src/router/`
   路由配置目录。
5. `src/store/`、`src/stores/`
   状态管理目录。
6. `src/styles/`
   全局主题与样式覆盖目录。
7. `src/views/`
   页面级视图目录。

关键文件索引：

1. `allstarlink-frontend/package.json`
   前端依赖与脚本配置。
2. `allstarlink-frontend/vite.config.js`
   Vite 构建配置。
3. `allstarlink-frontend/src/main.js`
   Vue 应用入口。
4. `allstarlink-frontend/src/router/index.js`
   路由入口。
5. `allstarlink-frontend/src/api/nodeApi.js`
   节点模块接口调用定义。
6. `allstarlink-frontend/src/components/MapContainer.vue`
   地图容器组件。
7. `allstarlink-frontend/src/views/NodesView.vue`
   节点页面视图。

### 2.3 旧版仪表盘项目 `allstarlink-dashboard`

目录结构：

```text
allstarlink-dashboard/
|- backend/
|  |- backend/
|     |- pom.xml
|     |- src/
|- frontend/
|  |- package.json
|  |- src/
|- logs/
|- MAP_PERFORMANCE_OPTIMIZATION.md
```

主要目录说明：

1. `allstarlink-dashboard/backend/backend/`
   旧版后端项目目录。
2. `allstarlink-dashboard/frontend/`
   旧版前端项目目录。
3. `allstarlink-dashboard/logs/`
   运行日志目录。
4. `MAP_PERFORMANCE_OPTIMIZATION.md`
   旧版地图性能优化说明。

旧版后端关键文件索引：

1. `allstarlink-dashboard/backend/backend/pom.xml`
   旧版后端依赖声明。
2. `allstarlink-dashboard/backend/backend/src/main/resources/application.properties`
   旧版后端配置文件。
3. `allstarlink-dashboard/backend/backend/src/main/java/com/allstarlink/dashboard/controller/`
   旧版控制器目录。
4. `allstarlink-dashboard/backend/backend/src/main/java/com/allstarlink/dashboard/service/`
   旧版服务目录。
5. `allstarlink-dashboard/backend/backend/src/main/java/com/allstarlink/dashboard/config/RedisConfig.java`
   旧版 Redis 配置文件。

旧版前端关键文件索引：

1. `allstarlink-dashboard/frontend/package.json`
   旧版前端依赖与脚本配置。
2. `allstarlink-dashboard/frontend/src/api/`
   旧版接口调用目录。
3. `allstarlink-dashboard/frontend/src/components/`
   旧版组件目录。
4. `allstarlink-dashboard/frontend/src/views/`
   旧版视图目录。

### 2.4 爬虫项目 `py_scraper`

目录结构：

```text
py_scraper/
|- AGENTS.md
|- requirements.txt
|- requirements_neo4j.txt
|- cleanup_neo4j.py
|- init_unique_id.py
|- run_neo4j_scraper.py
|- trigger_aredn_immediate_run.py
|- update_edge_batch_no.py
|- documents/
|- resource/
|- tests/
|- src/
   |- link_scraper/
      |- app/
      |- config/
      |- database/
      |- domain/
      |- models/
      |- modules/
      |- repositories/
      |- scrapers/
      |- services/
      |- sources/
      |- task_queue/
      |- utils/
      |- main.py
```

主要目录说明：

1. `src/link_scraper/app/`
   应用启动、容器组装、调度器与任务注册目录。
2. `src/link_scraper/config/`
   配置读取与常量定义目录。
3. `src/link_scraper/database/`
   MySQL 与 Neo4j 访问基础层。
4. `src/link_scraper/modules/`
   按数据源拆分的采集模块，当前包含 `allstarlink`、`aredn`、`brandmeister`、`other_source`。
5. `src/link_scraper/repositories/`
   数据落库与持久化访问目录。
6. `src/link_scraper/task_queue/`
   Redis 队列能力目录。
7. `src/link_scraper/utils/`
   批次、限流、日志、地理补充等公共工具目录。
8. `tests/`
   爬虫相关测试目录。

关键文件索引：

1. `py_scraper/requirements.txt`
   基础 Python 依赖清单。
2. `py_scraper/requirements_neo4j.txt`
   包含 Neo4j 与 Redis 在内的依赖清单。
3. `py_scraper/src/link_scraper/main.py`
   爬虫主入口。
4. `py_scraper/src/link_scraper/config/settings.py`
   爬虫配置定义。
5. `py_scraper/src/link_scraper/database/mysql_manager.py`
   MySQL 管理器。
6. `py_scraper/src/link_scraper/database/neo4j_manager.py`
   Neo4j 管理器。
7. `py_scraper/src/link_scraper/task_queue/priority_queue.py`
   Redis 队列实现。
8. `py_scraper/resource/`
   爬虫资源目录。
9. `py_scraper/documents/`
   爬虫侧文档目录。

### 2.5 文档与共享资源

1. `doc/`
   项目总体需求、重构说明、接口文档输出目录。
2. `doc/接口文档/`
   前后端联调用接口文档目录。
3. `resource/database/init.sql`
   MySQL 初始化脚本，包含 ODS、DIM 等表定义。

## 3. 技术栈

### 3.1 当前后端 `allstarlink-backend`

1. Java 8
2. Spring Boot 2.7.18
3. Spring Web
4. Spring Validation
5. Spring Actuator
6. Spring Data Redis
7. Spring Data Neo4j
8. MyBatis-Plus 3.5.7
9. MySQL Connector/J
10. Redisson Spring Boot Starter 4.0.0
11. Hutool 5.8.36
12. Lombok
13. Maven

### 3.2 当前前端 `allstarlink-frontend`

1. Vue 3
2. Vite 5
3. Vue Router 4
4. Pinia 2
5. Axios
6. Element Plus
7. ECharts
8. vue-echarts
9. Leaflet
10. vue-leaflet
11. AMap JS API Loader
12. lodash-es

### 3.3 旧版仪表盘 `allstarlink-dashboard`

旧版后端：

1. Java 8
2. Spring Boot 2.7.18
3. Spring Web
4. Spring Cache
5. Spring Validation
6. Spring Data Redis
7. MyBatis Spring Boot Starter 2.3.1
8. PageHelper 1.4.6
9. MyBatis-Plus 3.5.3.1
10. MySQL Connector/J
11. Lombok

旧版前端：

1. Vue 3
2. Vite 5
3. Vue Router 4
4. Pinia 2
5. Axios
6. Element Plus
7. ECharts
8. Leaflet
9. vue-leaflet
10. AMap JS API Loader

### 3.4 爬虫项目 `py_scraper`

1. Python
2. aiohttp
3. requests
4. beautifulsoup4
5. schedule
6. redis
7. neo4j
8. pymysql
9. sqlalchemy
10. pandas
11. numpy
12. geopy
13. reverse_geocoder
14. openpyxl

## 4. 编码规范

### 4.1 通用规则

1. 文档描述与代码实现不一致时，以当前仓库代码为准。
2. 新增代码应优先放入职责对应目录，不在无关目录中扩散实现。
3. 公共能力应优先抽取到通用层，避免重复实现。
4. 变更时应保持目录职责边界清晰。

### 4.2 后端编码规范

1. 遵循《阿里巴巴 Java 开发手册（嵩山版）》。
2. 接口设计遵循 RESTful 风格。
3. 类、接口、方法应提供注释。
4. 方法中的多步骤逻辑应按代码段添加分点注释。
5. 代码应保持低耦合、高内聚。
6. 通用处理逻辑应优先抽取为公共方法或公共组件。
7. 领域代码按 `controller`、`service`、`dao/repository`、`mapper`、`model` 等职责拆分。
8. 数据访问模型应与 `resource/database/init.sql` 中表结构对应。

### 4.3 前端编码规范

1. 前端项目基于 Vue 3 + Vite 组织。
2. 页面视图放在 `views/`，通用组件放在 `components/`。
3. 接口访问封装放在 `api/`。
4. 组合式逻辑放在 `composables/`。
5. 路由配置放在 `router/`。
6. 状态管理代码放在 `store/` 或 `stores/`。
7. 样式主题与全局覆盖样式放在 `styles/`。
8. 前后端联调接口应与后端接口文档保持一致。

### 4.4 爬虫项目编码规范

1. 生产实现目录为 `py_scraper/src/link_scraper/`。
2. 采集模块按数据源拆分，模块内部按 `jobs`、`schedules`、`services`、`repositories`、`source`、`models` 拆分职责。
3. 应用启动、任务注册与调度逻辑放在 `app/`。
4. MySQL、Neo4j、Redis 的基础访问能力放在 `database/`、`repositories/` 或 `task_queue/` 对应层级。
5. 公共能力放在 `utils/`，不在各数据源模块内重复实现。
6. ODS、DIM、图数据与 Redis 状态控制职责保持分层。
7. 测试代码放在 `tests/`。

## 5. 当前数据源与中间件

当前仓库已涉及以下基础设施：

1. MySQL
2. Redis
3. Neo4j

对应项目分布：

1. `allstarlink-backend`
   已接入 MySQL、Redis、Neo4j。
2. `allstarlink-dashboard/backend/backend`
   已接入 MySQL、Redis。
3. `py_scraper`
   已接入 MySQL、Redis、Neo4j。

## 6. 维护说明

1. 根目录 `AGENTS.md` 用于说明整个仓库。
2. 子项目如存在独立 `AGENTS.md`，用于补充该子项目内部约束。
3. 根目录文档与子项目文档冲突时，应以对应子项目当前代码结构为准。
