package com.allstarlink.dashboard.domain.map.converter;

import com.allstarlink.dashboard.domain.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.domain.map.enums.MapPointTypeEnum;
import com.allstarlink.dashboard.domain.map.model.response.MapPointResponse;
import org.springframework.stereotype.Component;

@Component
public class MapConverter {

    public MapPointResponse toPointResponse(MapNodeDO dataObject) {
        MapPointResponse response = new MapPointResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setSource(dataObject.getSource());
        response.setSourceNodeId(dataObject.getSourceNodeId());
        response.setName(dataObject.getName());
        response.setLatitude(dataObject.getLatitude());
        response.setLongitude(dataObject.getLongitude());
        response.setOnlineStatus(dataObject.getOnlineStatus());
        response.setPointType(MapPointTypeEnum.NODE.name());
        response.setClusterCount(1);
        return response;
    }
}
