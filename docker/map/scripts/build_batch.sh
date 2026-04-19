#!/usr/bin/env bash

set -euo pipefail

DATA_DIR="${DATA_DIR:-/opt/allstarlink/data}"
TILES_DIR="${TILES_DIR:-/opt/allstarlink/tiles}"
CONTAINER_NAME="${CONTAINER_NAME:-allstarlink-tile-builder}"
LAYER_NAME="${LAYER_NAME:-allstarlink_points}"
SOURCE="${SOURCE:-allstarlink}"

usage() {
  cat <<'EOF'
用法: ./build_batch.sh <batchNo>

示例:
  ./build_batch.sh 2026041810
  SOURCE=aredn ./build_batch.sh 2026041900

可选环境变量:
  DATA_DIR        GeoJSON 输入根目录，默认 /opt/allstarlink/data
  TILES_DIR       MBTiles 输出根目录，默认 /opt/allstarlink/tiles
  CONTAINER_NAME  tippecanoe 容器名，默认 allstarlink-tile-builder
  LAYER_NAME      矢量图层名，默认 allstarlink_points
  SOURCE          数据源编码，默认 allstarlink
EOF
}

if [[ $# -ne 1 ]]; then
  usage
  exit 1
fi

BATCH_NO="$1"

if [[ ! "$BATCH_NO" =~ ^[0-9]{10}$ ]]; then
  echo "错误: batchNo 格式必须为 yyyyMMddHH，例如 2026041810"
  exit 1
fi

INPUT_FILE="${DATA_DIR}/${SOURCE}/${SOURCE}_${BATCH_NO}.geojson"
OUTPUT_DIR="${TILES_DIR}/${SOURCE}"
OUTPUT_FILE="${OUTPUT_DIR}/${SOURCE}_${BATCH_NO}.mbtiles"

if [[ ! -f "$INPUT_FILE" ]]; then
  echo "错误: 找不到输入文件 $INPUT_FILE"
  exit 1
fi

mkdir -p "$OUTPUT_DIR"

if ! docker ps --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "错误: 容器 $CONTAINER_NAME 未运行，请先启动 docker compose"
  exit 1
fi

echo "开始切片: source=${SOURCE}, batchNo=${BATCH_NO}"
echo "输入文件: ${INPUT_FILE}"
echo "输出文件: ${OUTPUT_FILE}"

docker exec -i "$CONTAINER_NAME" mkdir -p "/workspace/data/${SOURCE}" "/workspace/tiles/${SOURCE}"

docker exec -i "$CONTAINER_NAME" \
  tippecanoe \
  -o "/workspace/tiles/${SOURCE}/${SOURCE}_${BATCH_NO}.mbtiles" \
  -zg \
  --drop-densest-as-needed \
  --extend-zooms-if-still-dropping \
  --force \
  --read-parallel \
  --layer="$LAYER_NAME" \
  "/workspace/data/${SOURCE}/${SOURCE}_${BATCH_NO}.geojson"

if [[ ! -f "$OUTPUT_FILE" ]]; then
  echo "错误: 切片命令执行完成，但未找到输出文件 $OUTPUT_FILE"
  exit 1
fi

echo "切片完成: ${OUTPUT_FILE}"
