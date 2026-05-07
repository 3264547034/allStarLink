# 地图中间件最小部署

这个目录提供地图切片与瓦片分发的最小部署方案，包含：

1. `tile-builder`
2. `tile-server`

## 目录约定

启动前请先在 Linux 服务器准备这些目录：

```text
/opt/allstarlink/data/
/opt/allstarlink/data/allstarlink/
/opt/allstarlink/data/aredn/
/opt/allstarlink/data/brandmeister/
/opt/allstarlink/tiles/
/opt/allstarlink/tiles/allstarlink/
/opt/allstarlink/tiles/aredn/
/opt/allstarlink/tiles/brandmeister/
```

- `/opt/allstarlink/data/`：GeoJSON 根目录
- `/opt/allstarlink/data/{source}/`：按数据源拆分存放 GeoJSON
- `/opt/allstarlink/tiles/`：切片根目录，同时存放 `config.json`
- `/opt/allstarlink/tiles/{source}/`：按数据源拆分存放 `mbtiles`

## docker compose

当前 compose 配置约定：

- `tile-builder`
  - `/opt/allstarlink/data -> /workspace/data`
  - `/opt/allstarlink/tiles -> /workspace/tiles`
- `tile-server`
  - `/opt/allstarlink/tiles -> /data`

这意味着：

1. `map_tile_trigger_server.py` 写入 `/opt/allstarlink/data/{source}/...`
2. `tippecanoe` 在容器内写入 `/workspace/tiles/{source}/...`
3. 宿主机最终产物位于 `/opt/allstarlink/tiles/{source}/...`
4. `TileServer GL` 从 `/data/{source}/...` 读取同一批 `mbtiles`

## 启动命令

```bash
docker compose -f docker/map/docker-compose.map.yml up -d --build
```

`tile-builder` 默认使用国内镜像源：

```text
swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/metacollin/tippecanoe:1.34.0
```

如果服务器仍无法拉取，可先手工执行：

```bash
docker pull swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/metacollin/tippecanoe:1.34.0
```

## 手工切片示例

```bash
docker exec -it allstarlink-tile-builder \
  tippecanoe \
  -o /workspace/tiles/allstarlink/allstarlink_2026041710.mbtiles \
  -zg \
  --drop-densest-as-needed \
  --extend-zooms-if-still-dropping \
  --force \
  --read-parallel \
  --layer=allstarlink_points \
  /workspace/data/allstarlink/allstarlink_2026041710.geojson
```

如果你希望在 Linux 上按批次直接执行，仓库里也提供了脚本：

```bash
chmod +x docker/map/scripts/build_batch.sh
./docker/map/scripts/build_batch.sh 2026041710
```

## 产物路径

以 `allstarlink` 为例：

输入：

```text
/opt/allstarlink/data/allstarlink/allstarlink_2026041710.geojson
```

输出：

```text
/opt/allstarlink/tiles/allstarlink/allstarlink_2026041710.mbtiles
```

## TileServer 访问路径

如果文件路径是：

```text
/opt/allstarlink/tiles/allstarlink/allstarlink_2026041710.mbtiles
```

则矢量瓦片 URL 为：

```text
http://localhost:8088/data/allstarlink_2026041710/{z}/{x}/{y}.pbf
```

如果后端和前端都部署在 Linux 服务器上，请把 `localhost` 替换成实际域名或 IP。
