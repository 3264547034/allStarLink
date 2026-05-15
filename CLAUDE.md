# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概览

AllStarLink 仪表盘系统，用于采集、存储和可视化业余无线电节点网络数据（AllStarLink、AREDN、BrandMeister）。

**子项目：**
- `allstarlink-backend/` — Java 后端（Spring Boot 2.7.18 + MyBatis-Plus）
- `allstarlink-frontend/` — Vue 3 前端（Vite 5 + Element Plus）
- `py_scraper/` — Python 数据采集爬虫（异步 + Redis 队列 + Neo4j）
- `allstarlink-dashboard/` — 旧版仪表盘（**请勿修改**）

**文档位置：**
- 设计文档：`doc/后端模块设计文档/`
- 接口文档：`doc/接口文档/`
- 实现文档：`doc/实现文档/`
- 数据源策略：`doc/数据源拓扑存储策略/`

## 常用命令

### 后端
```bash
cd allstarlink-backend
mvn package                  # 构建
mvn spring-boot:run          # 启动（:8082/api）
mvn test                     # 全量测试
mvn test -Dtest=ClassName    # 单测
```

### 前端
```bash
cd allstarlink-frontend
npm install
npm run dev    # 开发服务器（:3000，代理 /api → :8082）
npm run build  # 生产构建
```

### 爬虫
```bash
cd py_scraper
pip install -r requirements_neo4j.txt   # 安装依赖
python src/link_scraper/main.py         # 启动调度器
```

## 项目结构

### 后端（allstarlink-backend/）

```
src/main/java/com/allstarlink/dashboard/
├── framework/          # 通用基础层
│   ├── convention/     # Result<T>, PageResponse 统一返回体
│   ├── errorcode/      # 错误码枚举
│   ├── exception/      # 业务异常
│   ├── web/            # 全局异常处理
│   ├── cache/          # Redis 缓存封装
│   └── database/       # MyBatis-Plus 自动填充
├── integration/        # 中间件接入层
│   └── mysql/config/   # MyBatis-Plus 配置
└── module/             # 业务模块（按 controller/service/dao/mapper/model 分层）
    ├── node/           # 节点查询（AllStarLink/AREDN/BrandMeister）
    ├── stats/          # 统计概览
    ├── map/            # 历史地图拓扑（Neo4j）
    ├── maptile/        # 地图瓦片构建
    ├── metric/         # 指标模块（原子/派生/复合/SQL）
    ├── meta/           # 元数据管理
    └── dataSource/     # JDBC 动态数据源查询
```

**配置文件：** `src/main/resources/application.yml`
- 数据库连接（MySQL、Redis、Neo4j）
- 连接池配置
- 端口和上下文路径

### 前端（allstarlink-frontend/）

```
src/
├── api/                # 接口封装（httpClient, nodeApi, metricApi, metaApi）
├── components/         # 通用组件（地图、表格、图表）
├── composables/        # 组合式逻辑
├── router/             # 路由配置
├── stores/             # Pinia 状态管理
├── utils/              # 工具函数
└── views/              # 页面视图
    ├── metrics/        # 指标模块
    ├── meta/           # 元数据管理
    └── ...
```

**配置文件：** `vite.config.js`
- 开发服务器端口（3000）
- API 代理配置（/api → :8082）

### 爬虫（py_scraper/）

```
src/link_scraper/
├── app/                # 启动、DI、调度器
├── config/             # 配置管理（settings.py）
├── database/           # MySQL/Neo4j 基础访问层
├── task_queue/         # Redis 优先级队列
├── utils/              # 批次管理、限流、日志、地理增强
└── modules/            # 按数据源拆分
    ├── allstarlink/    # AllStarLink 数据源
    │   ├── jobs/       # 任务入口
    │   ├── schedules/  # 调度配置
    │   ├── services/   # 业务逻辑
    │   ├── repositories/ # 数据访问
    │   ├── source/     # 数据源客户端、解析器
    │   └── models/     # 领域模型、记录对象
    ├── aredn/          # AREDN 数据源
    └── brandmeister/   # BrandMeister 数据源
```

**配置文件：** `src/link_scraper/config/settings.py`
- 数据库连接配置（Neo4jConfig, RedisConfig, MySQLConfig）
- 数据源接口配置（AllStarLinkSourceConfig, ArednSourceConfig, BrandmeisterSourceConfig）
- 网络访问控制（NetworkRuntimeConfig）
- 任务调度配置（TaskScheduleConfig）

**配置加载：** 通过环境变量或代码中的默认值初始化，见 `app/container.py`

## 编码规范

### 通用规范

1. **先方案后代码** — AI 必须先给出实现方案，用户确认后再改动代码
2. **代码优先** — 文档与代码不一致时以代码为准；新增代码放入职责对应目录
3. **职责分离** — 不要跨目录扩散实现；公共能力抽取到对应的 utils 或 framework 层
4. **文档撰写** 当对某一个模块进行重要或者大规模改动时，检查doc目录下是否有对应知识文档需要更新的，当有架构变动时，也要检查claude.md是否需要更新，生成或者更新文档应该征得同意
5. **代码审查** 进行代码改动时要注意改动的代码是否会对其他模块的代码逻辑造成影响，代码编写注意低耦合高内聚，不要乱加兜底策略，也不要乱加临时变量
6. **Git要求** 将生成的项目代码主动添加vcs管理(非代码文件不用，测试类代码不用)
### 后端（Java）

- 遵循《阿里巴巴 Java 开发手册（嵩山版）》
- RESTful 接口设计
- 类和方法必须写 JavaDoc 注释（描述、参数、返回值）
- 方法体内多步骤逻辑按代码段添加分点注释：`/* 1. ... */` `/* 2. ... */`
- 通用处理逻辑优先抽取为公共方法

### 前端（Vue 3）

- 使用 Composition API
- 视图放 `views/`，组件放 `components/`
- 接口封装放 `api/`，组合逻辑放 `composables/`
- 状态管理放 `stores/`
- 方法体内多步骤逻辑按代码段添加分点注释
- 各个模块的css样式要单独抽出一个文件
### 爬虫（Python）

- 公共能力放 `utils/`，不在各数据源模块内重复实现
- ODS、DIM、图数据、Redis 状态控制职责保持分层
- 方法体内多步骤逻辑按代码段添加分点注释：`# 1. ...` `# 2. ...`
- 所有接口方法必须写 docstring 注释（描述、参数、返回值）

### 输出规范

AI 本次对话输出完后结尾加"爹我输出完了"

## 环境配置

### 后端配置来源

**文件：** `allstarlink-backend/src/main/resources/application.yml`

**包含：**
- MySQL 连接（`spring.datasource`）
- Redis 连接（`spring.redis`）
- Neo4j 连接（`spring.neo4j`）
- 服务器端口和上下文路径（`server`）

### 前端配置来源

**文件：** `allstarlink-frontend/vite.config.js`

**包含：**
- 开发服务器端口（`server.port`）
- API 代理配置（`server.proxy`）
- 路径别名（`resolve.alias`）

### 爬虫配置来源

**文件：** `py_scraper/src/link_scraper/config/settings.py`

**包含：**
- 数据库连接配置类（Neo4jConfig, RedisConfig, MySQLConfig）
- 数据源接口配置类（AllStarLinkSourceConfig, ArednSourceConfig, BrandmeisterSourceConfig）
- 网络访问控制配置（NetworkRuntimeConfig）
- 任务调度配置（TaskScheduleConfig）

**实例化位置：** `py_scraper/src/link_scraper/app/container.py`

## 关键设计模式

1. **策略模式** — 地图数据源查询、指标查询、历史图查询
2. **工厂模式** — JDBC 执行器工厂按数据源类型返回执行器
3. **模板方法** — 抽象 JDBC 查询执行器、抽象指标查询策略
4. **多级过滤归并** — 指标条件解析器按"指标默认 → 卡片默认 → 运行时请求"三层合并
5. **统一返回值** — 后端 `Result<T>`，前端 `httpClient` 拦截器自动解包 `data`

## 数据库表结构

**初始化脚本：**
- `resource/database/init_new.sql` — ODS、DIM 表
- `resource/database/meta.sql` — 元数据表
- `resource/database/metric.sql` — 指标模块表

**数据分层：**
- ODS 层：操作数据存储（`ods_asl_node_online_list`, `ods_asl_node_detail` 等）
- DIM 层：维度表（`dim_asl_node_detail` 等）
- Neo4j：图数据库（节点 + 关系）

## 注意事项

- `allstarlink-dashboard/` 是旧版代码，**请勿修改**
- 配置文件包含基础设施连接地址，注意勿泄露
- 后端 Mapper XML 在 `classpath*:mapper/**/*.xml`，开启下划线转驼峰
- `tools/` 目录存放的是论文排版工具脚本，与项目无关
