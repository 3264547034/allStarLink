package com.allstarlink.dashboard.module.map.converter;

import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchItemResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapEdgeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeResponse;
import org.springframework.stereotype.Component;

/**
 * 历史地图响应转换器。
 */
@Component
public class HistoryMapConverter {

    /**
     * 将批次号转换为前端批次项。
     *
     * @param batchNo 小时批次号
     * @return 批次响应
     */
    public HistoryMapBatchItemResponse toBatchItem(String batchNo) {
        HistoryMapBatchItemResponse response = new HistoryMapBatchItemResponse();
        response.setBatchNo(batchNo);
        response.setLabel(batchNo != null && batchNo.length() >= 10
                ? batchNo.substring(8, 10) + ":00"
                : batchNo);
        response.setHasPoints(Boolean.TRUE);
        response.setHasEdges(Boolean.TRUE);
        response.setHasNeo4jData(Boolean.TRUE);
        response.setHasLocalTile(Boolean.TRUE);
        response.setStatus("GENERATED");
        response.setStatusText("已生成");
        response.setSelectable(Boolean.TRUE);
        return response;
    }

    /**
     * 将图节点对象转换为接口节点对象。
     *
     * @param dataObject 图节点对象
     * @return 接口节点对象
     */
    public HistoryMapNodeResponse toNodeResponse(HistoryMapGraphNodeDO dataObject) {
        HistoryMapNodeResponse response = new HistoryMapNodeResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setBmDeviceType(dataObject.getBmDeviceType());
        response.setCallsign(dataObject.getCallsign());
        response.setLocation(dataObject.getLocation());
        response.setCountry(dataObject.getCountry());
        response.setConnections(dataObject.getConnections());
        response.setLongitude(dataObject.getLongitude());
        response.setLatitude(dataObject.getLatitude());
        response.setPrimary(Boolean.TRUE.equals(dataObject.getPrimary()));
        return response;
    }

    /**
     * 将图关系对象转换为接口边对象。
     *
     * @param dataObject 图关系对象
     * @return 接口边对象
     */
    public HistoryMapEdgeResponse toEdgeResponse(HistoryMapGraphEdgeDO dataObject) {
        HistoryMapEdgeResponse response = new HistoryMapEdgeResponse();

        // 1. 先写入弧线绘制所需的起终点和几何坐标。
        response.setSourceNodeId(dataObject.getSourceNodeId());
        response.setTargetNodeId(dataObject.getTargetNodeId());
        response.setSourceLng(dataObject.getSourceLng());
        response.setSourceLat(dataObject.getSourceLat());
        response.setTargetLng(dataObject.getTargetLng());
        response.setTargetLat(dataObject.getTargetLat());

        // 2. 再补充关系状态字段，便于前端后续扩展颜色或图例。
        response.setStatus(dataObject.getStatus());
        response.setDirection(dataObject.getDirection());
        response.setActive(dataObject.getActive());

        // 3. 最后补充视口排序权重，供前端按强弱调节线宽和透明度。
        response.setSourceDegree(dataObject.getSourceDegree());
        response.setTargetDegree(dataObject.getTargetDegree());
        response.setEdgeWeight(dataObject.getEdgeWeight());
        return response;
    }
}
