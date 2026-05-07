package com.allstarlink.dashboard.module.map.service;

import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapSubgraphResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;

/**
 * 历史地图服务接口。
 */
public interface HistoryMapService {

    /**
     * 查询近 30 天的批次状态列表。
     *
     * @param source 数据源编码
     * @param date   日期字符串，格式 yyyy-MM-dd
     * @return 批次列表
     */
    HistoryMapBatchListResponse listBatches(String source, String date);

    /**
     * 查询指定批次的瓦片元信息。
     *
     * @param source  数据源编码
     * @param batchNo 批次号
     * @return 瓦片元信息
     */
    HistoryMapTileMetaResponse getTileMeta(String source, String batchNo);

    /**
     * 查询指定节点的 N-hop 子图。
     *
     * @param source  数据源编码
     * @param batchNo 批次号
     * @param nodeId  节点 ID
     * @param hop     跳数
     * @return 子图响应
     */
    HistoryMapSubgraphResponse getSubgraphByNode(String source, String batchNo, String nodeId, Integer hop);

    /**
     * 查询指定节点所在的整个连通网络。
     *
     * @param source  数据源编码
     * @param batchNo 批次号
     * @param nodeId  节点 ID
     * @return 连通网络响应
     */
    HistoryMapSubgraphResponse getNetworkByNode(String source, String batchNo, String nodeId);

    /**
     * 查询指定批次的全量拓扑边。
     *
     * @param source  数据源编码
     * @param batchNo 批次号
     * @return 全量拓扑边响应
     */
    HistoryMapViewportEdgesResponse getAllEdges(String source, String batchNo);

    /**
     * 查询指定批次连接数最高的节点列表。
     *
     * @param source  数据源编码
     * @param batchNo 批次号
     * @param limit   返回上限
     * @return 高连接节点列表
     */
    HistoryMapTopNodeListResponse getTopConnectedNodes(String source, String batchNo, Integer limit);

    /**
     * 查询视口范围内的有限拓扑边。
     *
     * @param source  数据源编码
     * @param batchNo 批次号
     * @param west    最小经度
     * @param south   最小纬度
     * @param east    最大经度
     * @param north   最大纬度
     * @param zoom    缩放级别
     * @param limit   返回上限
     * @return 视口边响应
     */
    HistoryMapViewportEdgesResponse getEdgesByViewport(String source,
                                                       String batchNo,
                                                       Double west,
                                                       Double south,
                                                       Double east,
                                                       Double north,
                                                       Integer zoom,
                                                       Integer limit);
}
