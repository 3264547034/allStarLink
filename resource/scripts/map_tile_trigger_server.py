#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Linux 侧地图切片触发服务。

职责：
1. 接收后端上传的 GeoJSON 文件并保存到本机目录。
2. 接收指定 batchNo 的切片请求。
3. 在 Linux 本机执行 docker exec 调用 tippecanoe 完成切片。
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
TILES_DIR = os.getenv("MAP_TILE_TILES_DIR", "/opt/allstarlink/tiles/allstarlink")
CONTAINER_NAME = os.getenv("MAP_TILE_CONTAINER_NAME", "allstarlink-tile-builder")
DEFAULT_LAYER_NAME = os.getenv("MAP_TILE_LAYER_NAME", "allstarlink_points")
DEFAULT_MIN_ZOOM = int(os.getenv("MAP_TILE_MIN_ZOOM", "0"))
DEFAULT_MAX_ZOOM = int(os.getenv("MAP_TILE_MAX_ZOOM", "14"))

BATCH_NO_PATTERN = re.compile(r"^\d{10}$")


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
        if parsed.path == "/build-batch":
            self.handle_build_batch()
            return
        self.write_json(404, {"success": False, "message": "接口不存在"})

    def handle_upload_geojson(self, parsed):
        """
        处理 GeoJSON 上传请求。
        """
        query = parse_qs(parsed.query)
        batch_no = (query.get("batchNo") or [None])[0]
        if not self.is_valid_batch_no(batch_no):
            self.write_json(400, {"success": False, "message": "batchNo 格式必须为 yyyyMMddHH"})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            self.write_json(400, {"success": False, "message": "上传内容不能为空"})
            return

        file_path = self.resolve_geojson_path(batch_no)
        os.makedirs(DATA_DIR, exist_ok=True)

        with open(file_path, "wb") as file_obj:
            file_obj.write(self.rfile.read(content_length))

        self.write_json(200, {
            "success": True,
            "message": "GeoJSON 上传成功",
            "batchNo": batch_no,
            "path": file_path
        })

    def handle_build_batch(self):
        """
        处理切片触发请求。
        """
        body = self.read_json_body()
        batch_no = body.get("batchNo")
        if not self.is_valid_batch_no(batch_no):
            self.write_json(400, {"success": False, "message": "batchNo 格式必须为 yyyyMMddHH"})
            return

        geojson_path = self.resolve_geojson_path(batch_no)
        if not os.path.exists(geojson_path):
            self.write_json(400, {"success": False, "message": "GeoJSON 不存在: %s" % geojson_path})
            return

        layer_name = body.get("layerName") or DEFAULT_LAYER_NAME
        min_zoom = self.parse_int(body.get("minZoom"), DEFAULT_MIN_ZOOM)
        max_zoom = self.parse_int(body.get("maxZoom"), DEFAULT_MAX_ZOOM)
        mbtiles_path = self.resolve_mbtiles_path(batch_no)

        try:
            os.makedirs(TILES_DIR, exist_ok=True)

            # 1. 先根据 batchNo 拼出 Linux 本机的输入输出文件路径。
            # 2. 再通过 docker exec 调用容器内的 tippecanoe 执行切片。
            # 3. 最后校验目标 mbtiles 是否生成成功，并把结果返回给调用方。
            command = [
                "docker",
                "exec",
                CONTAINER_NAME,
                "tippecanoe",
                "-o", "/workspace/tiles/allstarlink_%s.mbtiles" % batch_no,
                "-Z", str(min_zoom),
                "-z", str(max_zoom),
                "-B", "0",
                "-r", "1",
                "--force",
                "--read-parallel",
                "--no-feature-limit",
                "--no-tile-size-limit",
                "--layer=%s" % layer_name,
                "/workspace/data/allstarlink_%s.geojson" % batch_no
            ]

            subprocess.run(command, check=True, capture_output=True, text=True)

            if not os.path.exists(mbtiles_path):
                raise RuntimeError("切片命令执行完成，但未找到 MBTiles: %s" % mbtiles_path)

            self.write_json(200, {
                "success": True,
                "message": "切片成功",
                "batchNo": batch_no,
                "path": mbtiles_path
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
    def resolve_geojson_path(batch_no):
        """
        解析 Linux 上的 GeoJSON 路径。
        """
        return os.path.join(DATA_DIR, "allstarlink_%s.geojson" % batch_no)

    @staticmethod
    def resolve_mbtiles_path(batch_no):
        """
        解析 Linux 上的 MBTiles 路径。
        """
        return os.path.join(TILES_DIR, "allstarlink_%s.mbtiles" % batch_no)


def main():
    """
    启动 HTTP 服务。
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(TILES_DIR, exist_ok=True)

    server = HTTPServer((HOST, PORT), MapTileTriggerHandler)
    print("map tile trigger server listening on %s:%s" % (HOST, PORT))
    print("data dir: %s" % DATA_DIR)
    print("tiles dir: %s" % TILES_DIR)
    print("container: %s" % CONTAINER_NAME)
    server.serve_forever()


if __name__ == "__main__":
    main()
