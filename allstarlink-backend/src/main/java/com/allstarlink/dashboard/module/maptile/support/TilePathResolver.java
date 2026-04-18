package com.allstarlink.dashboard.module.maptile.support;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * 地图切片文件路径解析器。
 *
 * <p>当前系统存在两套目录：</p>
 * <p>1. 开发机本地目录：用于后端导出 GeoJSON。</p>
 * <p>2. Linux 服务器目录：用于保存切片后的 MBTiles。</p>
 */
@Component
public class TilePathResolver {

    @Value("${map-tile.dev-base-dir:D:/Tools/developer/code/allstarLink_trae/temp/map-tiles}")
    private String localGeoJsonBaseDir;

    @Value("${map-tile.prod-base-dir:/opt/allstarlink/tiles/allstarlink}")
    private String remoteMbtilesBaseDir;

    /**
     * 解析本机 GeoJSON 导出目录。
     *
     * @return 本机 GeoJSON 目录
     */
    public Path resolveTileDirectory() {
        return Paths.get(localGeoJsonBaseDir);
    }

    /**
     * 解析指定批次的本机 GeoJSON 文件路径。
     *
     * @param batchNo 小时级批次号
     * @return GeoJSON 文件路径
     */
    public Path resolveGeoJsonPath(String batchNo) {
        return resolveTileDirectory().resolve("allstarlink_" + batchNo + ".geojson");
    }

    /**
     * 解析 Linux 服务器上的 MBTiles 文件路径。
     *
     * @param batchNo 小时级批次号
     * @return Linux 服务器上的 MBTiles 文件路径
     */
    public Path resolveMbtilesPath(String batchNo) {
        return Paths.get(remoteMbtilesBaseDir).resolve("allstarlink_" + batchNo + ".mbtiles");
    }

    /**
     * 解析指定批次的本机拓扑边缓存文件路径。
     *
     * @param batchNo 小时级批次号
     * @return 边缓存文件路径
     */
    public Path resolveTopologyEdgesPath(String batchNo) {
        return resolveTileDirectory().resolve("allstarlink_" + batchNo + "_edges.json");
    }

    /**
     * 解析指定批次的本机拓扑邻接索引文件路径。
     *
     * @param batchNo 小时级批次号
     * @return 邻接索引文件路径
     */
    public Path resolveTopologyAdjacencyPath(String batchNo) {
        return resolveTileDirectory().resolve("allstarlink_" + batchNo + "_adjacency.json");
    }
}
