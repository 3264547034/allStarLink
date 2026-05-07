package com.allstarlink.dashboard.module.map.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapSubgraphResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;
import com.allstarlink.dashboard.module.map.service.HistoryMapService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * 历史地图接口控制器。
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/map/history/{source}")
public class HistoryMapController {

    private final HistoryMapService historyMapService;

    /**
     * 查询近 30 天的批次状态列表。
     *
     * @param source 数据源编码
     * @param date   日期，兼容保留参数
     * @return 批次列表
     */
    @GetMapping("/batches")
    public Result<HistoryMapBatchListResponse> batches(@PathVariable("source") String source,
                                                       @RequestParam(value = "date", required = false) String date) {
        return Results.success(historyMapService.listBatches(source, date));
    }

    /**
     * 查询指定批次的瓦片元信息。
     *
     * @param source  数据源编码
     * @param batchNo 小时批次号
     * @return 瓦片元信息
     */
    @GetMapping("/tiles/meta")
    public Result<HistoryMapTileMetaResponse> tileMeta(@PathVariable("source") String source,
                                                       @RequestParam("batchNo") String batchNo) {
        return Results.success(historyMapService.getTileMeta(source, batchNo));
    }

    /**
     * 查询指定节点的 N-hop 子图。
     *
     * @param source  数据源编码
     * @param batchNo 小时批次号
     * @param nodeId  节点 ID
     * @param hop     跳数
     * @return 子图响应
     */
    @GetMapping("/subgraph/by-node")
    public Result<HistoryMapSubgraphResponse> subgraphByNode(@PathVariable("source") String source,
                                                             @RequestParam("batchNo") String batchNo,
                                                             @RequestParam("nodeId") String nodeId,
                                                             @RequestParam("hop") Integer hop) {
        return Results.success(historyMapService.getSubgraphByNode(source, batchNo, nodeId, hop));
    }

    /**
     * 查询指定节点所在的整个连通网络。
     *
     * @param source  数据源编码
     * @param batchNo 小时批次号
     * @param nodeId  节点 ID
     * @return 连通网络响应
     */
    @GetMapping("/network/by-node")
    public Result<HistoryMapSubgraphResponse> networkByNode(@PathVariable("source") String source,
                                                            @RequestParam("batchNo") String batchNo,
                                                            @RequestParam("nodeId") String nodeId) {
        return Results.success(historyMapService.getNetworkByNode(source, batchNo, nodeId));
    }

    /**
     * 查询指定批次的全量拓扑边。
     *
     * @param source  数据源编码
     * @param batchNo 小时批次号
     * @return 全量拓扑边
     */
    @GetMapping("/edges/all")
    public Result<HistoryMapViewportEdgesResponse> allEdges(@PathVariable("source") String source,
                                                            @RequestParam("batchNo") String batchNo) {
        return Results.success(historyMapService.getAllEdges(source, batchNo));
    }

    /**
     * 查询指定批次连接数最高的节点列表。
     *
     * @param source  数据源编码
     * @param batchNo 小时批次号
     * @param limit   返回上限
     * @return 高连接节点列表
     */
    @GetMapping("/nodes/top-connected")
    public Result<HistoryMapTopNodeListResponse> topConnectedNodes(@PathVariable("source") String source,
                                                                   @RequestParam("batchNo") String batchNo,
                                                                   @RequestParam(value = "limit", required = false) Integer limit) {
        return Results.success(historyMapService.getTopConnectedNodes(source, batchNo, limit));
    }

    /**
     * 查询视口范围内的有限拓扑边。
     *
     * @param source  数据源编码
     * @param batchNo 小时批次号
     * @param west    最小经度
     * @param south   最小纬度
     * @param east    最大经度
     * @param north   最大纬度
     * @param zoom    缩放级别
     * @param limit   返回上限
     * @return 视口边响应
     */
    @GetMapping("/edges/by-bbox")
    public Result<HistoryMapViewportEdgesResponse> edgesByBbox(@PathVariable("source") String source,
                                                               @RequestParam("batchNo") String batchNo,
                                                               @RequestParam("west") Double west,
                                                               @RequestParam("south") Double south,
                                                               @RequestParam("east") Double east,
                                                               @RequestParam("north") Double north,
                                                               @RequestParam(value = "zoom", required = false) Integer zoom,
                                                               @RequestParam(value = "limit", required = false) Integer limit) {
        return Results.success(historyMapService.getEdgesByViewport(
                source, batchNo, west, south, east, north, zoom, limit
        ));
    }
}
