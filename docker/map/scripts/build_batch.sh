#!/usr/bin/env bash

set -euo pipefail

# 1. 统一定义默认目录，和当前 docker-compose 挂载路径保持一致。
# 2. 如有需要，也允许通过环境变量覆盖，方便不同服务器复用。
DATA_DIR="${DATA_DIR:-/opt/allstarlink/data}"
TILES_DIR="${TILES_DIR:-/opt/allstarlink/tiles/allstarlink}"
CONTAINER_NAME="${CONTAINER_NAME:-allstarlink-tile-builder}"
LAYER_NAME="${LAYER_NAME:-allstarlink_points}"

usage() {
  cat <<'EOF'
用法：
  ./build_batch.sh <batchNo>

示例：
  ./build_batch.sh 2026041810

可选环境变量：
  DATA_DIR        GeoJSON 输入目录，默认 /opt/allstarlink/data
  TILES_DIR       MBTiles 输出目录，默认 /opt/allstarlink/tiles/allstarlink
  CONTAINER_NAME  tippecanoe 容器名，默认 allstarlink-tile-builder
  LAYER_NAME      矢量图层名，默认 allstarlink_points
EOF
}

if [[ $# -ne 1 ]]; then
  usage
  exit 1
fi

BATCH_NO="$1"

# 1. 批次号固定要求 10 位，格式为 yyyyMMddHH。
# 2. 这里先做输入校验，避免把错误参数直接传进 tippecanoe。
if [[ ! "$BATCH_NO" =~ ^[0-9]{10}$ ]]; then
  echo "错误：batchNo 格式必须为 yyyyMMddHH，例如 2026041810"
  exit 1
fi

INPUT_FILE="${DATA_DIR}/allstarlink_${BATCH_NO}.geojson"
OUTPUT_FILE="${TILES_DIR}/allstarlink_${BATCH_NO}.mbtiles"

# 1. 先检查输入 GeoJSON 是否存在。
# 2. 如果不存在，直接中断，避免生成空切片。
if [[ ! -f "$INPUT_FILE" ]]; then
  echo "错误：找不到输入文件 $INPUT_FILE"
  exit 1
fi

# 1. 确保输出目录存在。
# 2. 即便目录不存在，也在执行前自动创建。
mkdir -p "$TILES_DIR"

# 1. 确认 tippecanoe 容器已经启动。
# 2. 如果容器不存在或未运行，给出明确错误提示。
if ! docker ps --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "错误：容器 $CONTAINER_NAME 未运行，请先启动 docker compose"
  exit 1
fi

echo "开始切片：batchNo=${BATCH_NO}"
echo "输入文件：${INPUT_FILE}"
echo "输出文件：${OUTPUT_FILE}"

# 1. 通过 docker exec 进入 tippecanoe 容器执行切片。
# 2. 使用固定参数生成历史点图层，保证和前端 layerName 保持一致。
# 3. --force 允许同批次重复生成，便于调试和补跑。
docker exec -i "$CONTAINER_NAME" \
  tippecanoe \
  -o "/workspace/tiles/allstarlink_${BATCH_NO}.mbtiles" \
  -zg \
  --drop-densest-as-needed \
  --extend-zooms-if-still-dropping \
  --force \
  --read-parallel \
  --layer="$LAYER_NAME" \
  "/workspace/data/allstarlink_${BATCH_NO}.geojson"

# 1. 切片结束后检查输出文件是否已经生成。
# 2. 如果文件不存在，说明容器命令虽然返回了，但产物不符合预期。
if [[ ! -f "$OUTPUT_FILE" ]]; then
  echo "错误：切片命令执行完成，但未找到输出文件 $OUTPUT_FILE"
  exit 1
fi

echo "切片完成：${OUTPUT_FILE}"
