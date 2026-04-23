package com.allstarlink.dashboard.module.map.dao.repository.impl;

import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;

import java.util.List;

/**
 * 历史地图图查询策略接口。
 */
public interface HistoryMapGraphQueryStrategy {

    /**
     * 返回当前策略支持的数据源。
     *
     * @return 数据源枚举
     */
    MapSourceEnum getSource();

    /**
     * 查询指定批次范围内 Neo4j 存在数据的小时批次。
     *
     * @param startBatchNo 起始小时批次号，格式 yyyyMMddHH
     * @param endBatchNo   结束小时批次号，格式 yyyyMMddHH
     * @return 有数据的批次号列表
     */
    List<String> listAvailableBatchNos(String startBatchNo, String endBatchNo);

    /**
     * 查询指定节点的一跳关系边。
     *
     * @param batchNo 小时批次号
     * @param nodeId  节点 ID
     * @param limit   返回上限
     * @return 一跳边列表
     */
    List<HistoryMapGraphEdgeDO> listEdgesByNode(String batchNo, String nodeId, int limit);

    /**
     * 查询指定节点的一跳邻居节点。
     *
     * @param batchNo 小时批次号
     * @param nodeId  节点 ID
     * @param limit   返回上限
     * @return 节点列表
     */
    List<HistoryMapGraphNodeDO> listNodesByNode(String batchNo, String nodeId, int limit);

    /**
     * 查询指定视口内的关系边。
     *
     * @param batchNo 小时批次号
     * @param west    最小经度
     * @param south   最小纬度
     * @param east    最大经度
     * @param north   最大纬度
     * @param limit   返回上限
     * @return 视口边列表
     */
    List<HistoryMapGraphEdgeDO> listEdgesByViewport(String batchNo,
                                                    double west,
                                                    double south,
                                                    double east,
                                                    double north,
                                                    int limit);

    /**
     * 查询指定批次的全量关系边。
     *
     * @param batchNo 小时批次号
     * @return 全量边列表
     */
    List<HistoryMapGraphEdgeDO> listAllEdgesByBatch(String batchNo);

    /**
     * 查询指定批次的全量节点。
     *
     * @param batchNo 小时批次号
     * @return 全量节点列表
     */
    List<HistoryMapGraphNodeDO> listAllNodesByBatch(String batchNo);
}
