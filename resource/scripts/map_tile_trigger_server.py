#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Linux 地图切片触发服务。

职责：
1. 接收后端上传的 GeoJSON 文件并保存到 Linux 本机目录。
2. 接收后端上传的拓扑缓存文件并保存到 Linux 本机目录。
3. 接收指定 batchNo 的切片请求。
4. 在 Linux 本机执行 docker exec 调用 tippecanoe 完成切片。
5. 切片完成后自动重建 TileServer GL 的 config.json，并发送 HUP 信号热重载。
"""

import json
import os
import re
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse


HOST = os.getenv("MAP_TILE_TRIGGER_HOST", "0.0.0.0")
PORT = int(os.getenv("MAP_TILE_TRIGGER_PORT", "8090"))
DATA_DIR = os.getenv("MAP_TILE_DATA_DIR", "/opt/allstarlink/data")
TILES_DIR = os.getenv("MAP_TILE_TILES_DIR", "/opt/allstarlink/tiles")
TOPOLOGY_DIR = os.getenv("MAP_TILE_TOPOLOGY_DIR", "/opt/allstarlink/topology")
TILES_ROOT_DIR = os.getenv("MAP_TILE_TILES_ROOT_DIR", "/opt/allstarlink/tiles")
CONTAINER_NAME = os.getenv("MAP_TILE_CONTAINER_NAME", "allstarlink-tile-builder")
TILE_SERVER_CONTAINER = os.getenv("MAP_TILE_SERVER_CONTAINER_NAME", "allstarlink-tile-server")
TILE_SERVER_CONFIG_PATH = os.getenv(
    "MAP_TILE_SERVER_CONFIG_PATH",
    os.path.join(TILES_ROOT_DIR, "config.json")
)
DEFAULT_LAYER_NAME = os.getenv("MAP_TILE_LAYER_NAME", "allstarlink_points")
DEFAULT_MIN_ZOOM = int(os.getenv("MAP_TILE_MIN_ZOOM", "0"))
DEFAULT_MAX_ZOOM = int(os.getenv("MAP_TILE_MAX_ZOOM", "14"))

BATCH_NO_PATTERN = re.compile(r"^\d{10}$")
SUPPORTED_SOURCES = ("allstarlink", "aredn", "brandmeister")


class MapTileTriggerHandler(BaseHTTPRequestHandler):
    """
    地图切片触发 HTTP 处理器。
    """

    def do_POST(self):
        """
        根据路径分发上传和切片请求。
        """
        parsed = urlparse(self.path)
        if parsed.path == "/upload-geojson":
            self.handle_upload_geojson(parsed)
            return
        if parsed.path == "/upload-topology":
            self.handle_upload_topology(parsed)
            return
        if parsed.path == "/build-batch":
            self.handle_build_batch()
            return
        self.write_json(404, {"success": False, "message": "接口不存在"})

    def handle_upload_geojson(self, parsed):
        """
        处理 GeoJSON 上传请求。
        """
        query = parse_qs(parsed.query)
        source = self.parse_source((query.get("source") or [None])[0])
        batch_no = (query.get("batchNo") or [None])[0]
        if not source:
            self.write_json(400, {"success": False, "message": "source 不支持"})
            return
        if not self.is_valid_batch_no(batch_no):
            self.write_json(400, {"success": False, "message": "batchNo 格式必须为 yyyyMMddHH"})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            self.write_json(400, {"success": False, "message": "上传内容不能为空"})
            return

        file_path = self.resolve_geojson_path(source, batch_no)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        with open(file_path, "wb") as file_obj:
            file_obj.write(self.rfile.read(content_length))

        self.write_json(200, {
            "success": True,
            "message": "GeoJSON 上传成功",
            "source": source,
            "batchNo": batch_no,
            "path": file_path
        })

    def handle_upload_topology(self, parsed):
        """
        处理拓扑缓存上传请求。
        """
        query = parse_qs(parsed.query)
        source = self.parse_source((query.get("source") or [None])[0])
        batch_no = (query.get("batchNo") or [None])[0]
        cache_type = (query.get("type") or [None])[0]
        if not source:
            self.write_json(400, {"success": False, "message": "source 不支持"})
            return
        if not self.is_valid_batch_no(batch_no):
            self.write_json(400, {"success": False, "message": "batchNo 格式必须为 yyyyMMddHH"})
            return
        if cache_type not in ("edges", "adjacency"):
            self.write_json(400, {"success": False, "message": "type 仅支持 edges 或 adjacency"})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            self.write_json(400, {"success": False, "message": "上传内容不能为空"})
            return

        file_path = self.resolve_topology_path(source, batch_no, cache_type)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        with open(file_path, "wb") as file_obj:
            file_obj.write(self.rfile.read(content_length))

        self.write_json(200, {
            "success": True,
            "message": "拓扑缓存上传成功",
            "source": source,
            "batchNo": batch_no,
            "type": cache_type,
            "path": file_path
        })

    def handle_build_batch(self):
        """
        处理切片触发请求。
        """
        body = self.read_json_body()
        source = self.parse_source(body.get("source"))
        batch_no = body.get("batchNo")
        if not source:
            self.write_json(400, {"success": False, "message": "source 不支持"})
            return
        if not self.is_valid_batch_no(batch_no):
            self.write_json(400, {"success": False, "message": "batchNo 格式必须为 yyyyMMddHH"})
            return

        geojson_path = self.resolve_geojson_path(source, batch_no)
        if not os.path.exists(geojson_path):
            self.write_json(400, {"success": False, "message": "GeoJSON 不存在: %s" % geojson_path})
            return

        layer_name = body.get("layerName") or DEFAULT_LAYER_NAME
        min_zoom = self.parse_int(body.get("minZoom"), DEFAULT_MIN_ZOOM)
        max_zoom = self.parse_int(body.get("maxZoom"), DEFAULT_MAX_ZOOM)
        mbtiles_path = self.resolve_mbtiles_path(source, batch_no)

        try:
            os.makedirs(os.path.dirname(mbtiles_path), exist_ok=True)
            self.ensure_container_source_directories(source)

            # 1. 先根据 batchNo 组装容器内的输入输出路径。
            # 2. 再通过 docker exec 调用 tippecanoe 执行切片。
            # 3. 这里显式关闭低缩放层默认抽稀，尽量在大视野下保留更多节点。
            command = [
                "docker",
                "exec",
                CONTAINER_NAME,
                "tippecanoe",
                "-o", self.resolve_container_mbtiles_path(source, batch_no),
                "-Z", str(min_zoom),
                "-z", str(max_zoom),
                "-B", "0",
                "-r", "1",
                "--force",
                "--read-parallel",
                "--no-feature-limit",
                "--no-tile-size-limit",
                "--layer=%s" % layer_name,
                self.resolve_container_geojson_path(source, batch_no)
            ]

            subprocess.run(
                command,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )

            if not os.path.exists(mbtiles_path):
                raise RuntimeError("切片命令执行完成，但未找到 MBTiles: %s" % mbtiles_path)

            # 4. 切片成功后自动重建 TileServer GL 配置，确保新批次被注册。
            # 5. 仅在配置内容变化时发送 HUP 信号，避免无意义热重载。
            config_reloaded = refresh_tileserver_config()

            self.write_json(200, {
                "success": True,
                "message": "切片成功",
                "source": source,
                "batchNo": batch_no,
                "path": mbtiles_path,
                "tileServerConfigReloaded": config_reloaded
            })
        except subprocess.CalledProcessError as exception:
            stderr = (exception.stderr or "").strip()
            stdout = (exception.stdout or "").strip()
            message = stderr if stderr else stdout
            self.write_json(500, {
                "success": False,
                "message": "tippecanoe 执行失败: %s" % message
            })
        except Exception as exception:
            self.write_json(500, {
                "success": False,
                "message": str(exception)
            })

    def read_json_body(self):
        """
        读取 JSON 请求体。
        """
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            return {}
        raw_body = self.rfile.read(content_length)
        if not raw_body:
            return {}
        return json.loads(raw_body.decode("utf-8"))

    def write_json(self, status_code, payload):
        """
        输出 JSON 响应。
        """
        response_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_body)))
        self.end_headers()
        self.wfile.write(response_body)

    def log_message(self, fmt, *args):
        """
        输出访问日志。
        """
        print("[map-tile-trigger] " + fmt % args)

    @staticmethod
    def is_valid_batch_no(batch_no):
        """
        校验 batchNo。
        """
        return bool(batch_no and BATCH_NO_PATTERN.match(batch_no))

    @staticmethod
    def parse_int(value, default_value):
        """
        安全解析整数。
        """
        try:
            return int(value)
        except (TypeError, ValueError):
            return default_value

    @staticmethod
    def parse_source(source):
        """
        解析并校验 source。
        """
        if not source:
            return None
        source = str(source).strip().lower()
        return source if source in SUPPORTED_SOURCES else None

    @classmethod
    def ensure_container_source_directories(cls, source):
        """
        Ensure the per-source directories exist inside the tile builder container
        before invoking tippecanoe.
        """
        directories = [
            "/workspace/data/%s" % source,
            "/workspace/tiles/%s" % source
        ]
        for directory in directories:
            subprocess.run(
                ["docker", "exec", CONTAINER_NAME, "mkdir", "-p", directory],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )

    @classmethod
    def resolve_source_data_dir(cls, source):
        """
        解析 source 对应的数据目录。
        """
        return os.path.join(DATA_DIR, source)

    @classmethod
    def resolve_source_tiles_dir(cls, source):
        """
        解析 source 对应的切片目录。
        """
        return os.path.join(TILES_ROOT_DIR, source)

    @classmethod
    def resolve_source_topology_dir(cls, source):
        """
        解析 source 对应的拓扑目录。
        """
        return os.path.join(TOPOLOGY_DIR, source)

    @classmethod
    def resolve_geojson_path(cls, source, batch_no):
        """
        解析 Linux 上的 GeoJSON 路径。
        """
        return os.path.join(cls.resolve_source_data_dir(source), "%s_%s.geojson" % (source, batch_no))

    @classmethod
    def resolve_mbtiles_path(cls, source, batch_no):
        """
        解析 Linux 上的 MBTiles 路径。
        """
        return os.path.join(cls.resolve_source_tiles_dir(source), "%s_%s.mbtiles" % (source, batch_no))

    @classmethod
    def resolve_topology_path(cls, source, batch_no, cache_type):
        """
        解析 Linux 上的拓扑缓存文件路径。
        """
        return os.path.join(
            cls.resolve_source_topology_dir(source),
            "%s_%s_%s.json" % (source, batch_no, cache_type)
        )

    @classmethod
    def resolve_container_geojson_path(cls, source, batch_no):
        """
        解析容器内 GeoJSON 路径。
        """
        return "/workspace/data/%s/%s_%s.geojson" % (source, source, batch_no)

    @classmethod
    def resolve_container_mbtiles_path(cls, source, batch_no):
        """
        解析容器内 MBTiles 路径。
        """
        return "/workspace/tiles/%s/%s_%s.mbtiles" % (source, source, batch_no)


def build_tileserver_config():
    """
    扫描当前 mbtiles 目录，并生成 TileServer GL 的多数据源配置。
    """
    data_sources = {}
    config_base_dir = os.path.dirname(TILE_SERVER_CONFIG_PATH)
    scan_directories = []

    if os.path.exists(TILES_ROOT_DIR):
        for item in sorted(os.listdir(TILES_ROOT_DIR)):
            directory = os.path.join(TILES_ROOT_DIR, item)
            if os.path.isdir(directory):
                scan_directories.append(directory)

    for directory in scan_directories:
        for file_name in sorted(os.listdir(directory)):
            if not file_name.endswith(".mbtiles"):
                continue
            tileset_name = os.path.splitext(file_name)[0]
            mbtiles_path = os.path.join(directory, file_name)
            data_sources[tileset_name] = {
                "mbtiles": os.path.relpath(mbtiles_path, config_base_dir)
            }

    # 只显式声明 data 段，避免覆盖镜像内置的 styles/icons/fonts 静态资源路径。
    return {
        "data": data_sources
    }


def refresh_tileserver_config():
    """
    重建 TileServer GL 配置，并在内容变化时发送 HUP 信号进行热重载。
    """
    new_config = build_tileserver_config()
    new_content = json.dumps(new_config, ensure_ascii=False, indent=2) + "\n"

    old_content = ""
    if os.path.exists(TILE_SERVER_CONFIG_PATH):
        with open(TILE_SERVER_CONFIG_PATH, "r", encoding="utf-8") as file_obj:
            old_content = file_obj.read()

    if new_content == old_content:
        return False

    with open(TILE_SERVER_CONFIG_PATH, "w", encoding="utf-8") as file_obj:
        file_obj.write(new_content)

    subprocess.run(
        ["docker", "kill", "-s", "HUP", TILE_SERVER_CONTAINER],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True
    )
    return True


def main():
    """
    启动 HTTP 服务。
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(TOPOLOGY_DIR, exist_ok=True)
    os.makedirs(TILES_ROOT_DIR, exist_ok=True)
    for source in SUPPORTED_SOURCES:
        os.makedirs(MapTileTriggerHandler.resolve_source_data_dir(source), exist_ok=True)
        os.makedirs(MapTileTriggerHandler.resolve_source_tiles_dir(source), exist_ok=True)
        os.makedirs(MapTileTriggerHandler.resolve_source_topology_dir(source), exist_ok=True)

    # 1. 服务启动时先初始化一次 TileServer GL 配置，保证已有批次可被自动注册。
    # 2. 如果 tile-server 当前已运行，这一步会在配置变更时顺手完成一次热重载。
    try:
        refresh_tileserver_config()
    except Exception as exception:
        print("failed to initialize tile server config: %s" % exception)

    server = HTTPServer((HOST, PORT), MapTileTriggerHandler)
    print("map tile trigger server listening on %s:%s" % (HOST, PORT))
    print("data dir: %s" % DATA_DIR)
    print("tiles root dir: %s" % TILES_ROOT_DIR)
    print("topology dir: %s" % TOPOLOGY_DIR)
    print("container: %s" % CONTAINER_NAME)
    print("tile-server container: %s" % TILE_SERVER_CONTAINER)
    print("tile-server config: %s" % TILE_SERVER_CONFIG_PATH)
    server.serve_forever()


if __name__ == "__main__":
    main()
