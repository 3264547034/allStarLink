package com.allstarlink.dashboard.module.map.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeEdgesResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;
import com.allstarlink.dashboard.module.map.service.HistoryMapService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * 历史地图接口控制器。
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/map/history/allstarlink")
public class HistoryMapController {

    private final HistoryMapService historyMapService;

    /**
     * 查询某日可用的历史批次。
     *
     * @param date 日期，格式 yyyy-MM-dd
     * @return 批次列表
     */
    @GetMapping("/batches")
    public Result<HistoryMapBatchListResponse> batches(@RequestParam(value = "date", required = false) String date) {
        return Results.success(historyMapService.listAllStarLinkBatches(date));
    }

    /**
     * 查询某个批次的瓦片元信息。
     *
     * @param batchNo 小时批次号
     * @return 瓦片元信息
     */
    @GetMapping("/tiles/meta")
    public Result<HistoryMapTileMetaResponse> tileMeta(@RequestParam("batchNo") String batchNo) {
        return Results.success(historyMapService.getAllStarLinkTileMeta(batchNo));
    }

    /**
     * 查询单个节点的一跳关系。
     *
     * @param batchNo 小时批次号
     * @param nodeId  节点 ID
     * @param limit   返回上限
     * @return 一跳关系
     */
    @GetMapping("/edges/by-node")
    public Result<HistoryMapNodeEdgesResponse> edgesByNode(@RequestParam("batchNo") String batchNo,
                                                           @RequestParam("nodeId") String nodeId,
                                                           @RequestParam(value = "limit", required = false) Integer limit) {
        return Results.success(historyMapService.getAllStarLinkEdgesByNode(batchNo, nodeId, limit));
    }

    /**
     * 查询当前批次连接数最高的节点列表。
     *
     * @param batchNo 小时批次号
     * @param limit   返回上限
     * @return 高连接节点列表
     */
    @GetMapping("/nodes/top-connected")
    public Result<HistoryMapTopNodeListResponse> topConnectedNodes(@RequestParam("batchNo") String batchNo,
                                                                   @RequestParam(value = "limit", required = false) Integer limit) {
        return Results.success(historyMapService.getAllStarLinkTopNodes(batchNo, limit));
    }

    /**
     * 查询视口内的有限关系边。
     *
     * @param batchNo 小时批次号
     * @param west    最小经度
     * @param south   最小纬度
     * @param east    最大经度
     * @param north   最大纬度
     * @param zoom    地图缩放级别
     * @param limit   返回上限
     * @return 视口关系边
     */
    @GetMapping("/edges/by-bbox")
    public Result<HistoryMapViewportEdgesResponse> edgesByBbox(@RequestParam("batchNo") String batchNo,
                                                               @RequestParam("west") Double west,
                                                               @RequestParam("south") Double south,
                                                               @RequestParam("east") Double east,
                                                               @RequestParam("north") Double north,
                                                               @RequestParam(value = "zoom", required = false) Integer zoom,
                                                               @RequestParam(value = "limit", required = false) Integer limit) {
        return Results.success(historyMapService.getAllStarLinkEdgesByViewport(
                batchNo, west, south, east, north, zoom, limit
        ));
    }
}
