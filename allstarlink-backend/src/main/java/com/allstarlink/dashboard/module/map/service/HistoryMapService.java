package com.allstarlink.dashboard.module.map.service;

import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeEdgesResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;

/**
 * 历史地图服务接口。
 */
public interface HistoryMapService {

    /**
     * 查询某天可用的小时批次。
     *
     * @param date 日期字符串，格式 yyyy-MM-dd
     * @return 批次列表
     */
    HistoryMapBatchListResponse listAllStarLinkBatches(String date);

    /**
     * 查询某个批次的瓦片元信息。
     *
     * @param batchNo 批次号
     * @return 瓦片元信息
     */
    HistoryMapTileMetaResponse getAllStarLinkTileMeta(String batchNo);

    /**
     * 查询节点一跳关系。
     *
     * @param batchNo 批次号
     * @param nodeId  节点 ID
     * @param limit   返回上限
     * @return 一跳关系响应
     */
    HistoryMapNodeEdgesResponse getAllStarLinkEdgesByNode(String batchNo, String nodeId, Integer limit);

    /**
     * 查询指定批次连接数最高的节点列表。
     *
     * @param batchNo 批次号
     * @param limit   返回上限
     * @return 高连接节点列表
     */
    HistoryMapTopNodeListResponse getAllStarLinkTopNodes(String batchNo, Integer limit);

    /**
     * 查询视口内的有限关系边。
     *
     * @param batchNo 批次号
     * @param west    最小经度
     * @param south   最小纬度
     * @param east    最大经度
     * @param north   最大纬度
     * @param zoom    缩放级别
     * @param limit   返回上限
     * @return 视口关系响应
     */
    HistoryMapViewportEdgesResponse getAllStarLinkEdgesByViewport(String batchNo,
                                                                  Double west,
                                                                  Double south,
                                                                  Double east,
                                                                  Double north,
                                                                  Integer zoom,
                                                                  Integer limit);
}
