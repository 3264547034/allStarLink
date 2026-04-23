package com.allstarlink.dashboard.module.map.dao.repository.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.dao.repository.HistoryMapGraphRepository;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import org.springframework.stereotype.Repository;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 历史地图 Neo4j 查询仓储实现。
 */
@Repository
public class HistoryMapGraphRepositoryImpl implements HistoryMapGraphRepository {

    private final Map<MapSourceEnum, HistoryMapGraphQueryStrategy> strategyMap;

    public HistoryMapGraphRepositoryImpl(List<HistoryMapGraphQueryStrategy> strategies) {
        this.strategyMap = new LinkedHashMap<MapSourceEnum, HistoryMapGraphQueryStrategy>();
        for (HistoryMapGraphQueryStrategy item : strategies) {
            strategyMap.put(item.getSource(), item);
        }
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listEdgesByNode(MapSourceEnum source, String batchNo, String nodeId, int limit) {
        return getRequiredStrategy(source).listEdgesByNode(batchNo, nodeId, limit);
    }

    @Override
    public List<String> listAvailableBatchNos(MapSourceEnum source, String startBatchNo, String endBatchNo) {
        return getRequiredStrategy(source).listAvailableBatchNos(startBatchNo, endBatchNo);
    }

    @Override
    public List<HistoryMapGraphNodeDO> listNodesByNode(MapSourceEnum source, String batchNo, String nodeId, int limit) {
        return getRequiredStrategy(source).listNodesByNode(batchNo, nodeId, limit);
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listEdgesByViewport(MapSourceEnum source,
                                                           String batchNo,
                                                           double west,
                                                           double south,
                                                           double east,
                                                           double north,
                                                           int limit) {
        return getRequiredStrategy(source).listEdgesByViewport(batchNo, west, south, east, north, limit);
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listAllEdgesByBatch(MapSourceEnum source, String batchNo) {
        return getRequiredStrategy(source).listAllEdgesByBatch(batchNo);
    }

    @Override
    public List<HistoryMapGraphNodeDO> listAllNodesByBatch(MapSourceEnum source, String batchNo) {
        return getRequiredStrategy(source).listAllNodesByBatch(batchNo);
    }

    private HistoryMapGraphQueryStrategy getRequiredStrategy(MapSourceEnum source) {
        HistoryMapGraphQueryStrategy strategy = strategyMap.get(source);
        if (strategy == null) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "未找到对应的数据源图查询策略: " + source.getCode());
        }
        return strategy;
    }
}
