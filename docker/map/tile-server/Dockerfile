FROM maptiler/tileserver-gl-light:latest

# 1. 统一把 mbtiles 挂载到 /data 目录。
# 2. TileServer 会自动识别该目录下的 mbtiles 文件并对外提供访问。
WORKDIR /data

CMD ["tileserver-gl-light", "--port", "8080"]
