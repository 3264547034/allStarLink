# 地图中间件最小部署

这个目录提供一个不带 `nginx` 的最小地图中间件方案，只包含：

1. `tile-builder`
2. `tile-server`

## 目录约定

启动前请先在 Linux 服务器准备这两个目录：

```text
/opt/allstarlink/data/
/opt/allstarlink/tiles/allstarlink/
```

- `/opt/allstarlink/data/`：放后端导出的 GeoJSON
- `/opt/allstarlink/tiles/allstarlink/`：放 `mbtiles`

## 启动命令

```bash
docker compose -f docker/map/docker-compose.map.yml up -d --build
```

如果服务器无法直接访问 Docker Hub，可先手工拉取 `tippecanoe` 镜像：

```bash
docker pull swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/metacollin/tippecanoe:1.34.0
docker tag swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/metacollin/tippecanoe:1.34.0 docker.io/metacollin/tippecanoe:1.34.0
```

## 手工切片示例

```bash
docker exec -it allstarlink-tile-builder \
  tippecanoe \
  -o /workspace/tiles/allstarlink_2026041710.mbtiles \
  -zg \
  --drop-densest-as-needed \
  --extend-zooms-if-still-dropping \
  --force \
  --read-parallel \
  --layer=allstarlink_points \
  /workspace/data/allstarlink_2026041710.geojson
```

如果你希望在 Linux 上直接按批次执行，仓库里也提供了一个脚本：

```bash
chmod +x docker/map/scripts/build_batch.sh
./docker/map/scripts/build_batch.sh 2026041710
```

脚本默认读取：

```text
/opt/allstarlink/data/allstarlink_2026041710.geojson
```

并输出到：

```text
/opt/allstarlink/tiles/allstarlink/allstarlink_2026041710.mbtiles
```

## TileServer 访问路径

如果文件名是：

```text
allstarlink_2026041710.mbtiles
```

则矢量瓦片 URL 为：

```text
http://localhost:8088/data/allstarlink_2026041710/{z}/{x}/{y}.pbf
```

## 后端配置建议

当前后端历史地图接口返回的 `tileUrl` 应与 TileServer 路径一致，建议配置为：

```yaml
map:
  history:
    allstarlink:
      tile-url-pattern: http://47.99.202.22:8088/data/allstarlink_{batchNo}/{z}/{x}/{y}.pbf
```

如果后端和前端都部署在 Linux 服务器上，请把 `localhost` 改成实际可访问域名或 IP。
