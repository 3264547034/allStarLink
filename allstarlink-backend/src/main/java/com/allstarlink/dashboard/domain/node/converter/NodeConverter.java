package com.allstarlink.dashboard.domain.node.converter;

import com.allstarlink.dashboard.domain.node.dao.entity.NodeDO;
import com.allstarlink.dashboard.domain.node.model.response.NodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.NodeSummaryResponse;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.util.Collections;
import java.util.Map;

@Component
@RequiredArgsConstructor
public class NodeConverter {

    private final ObjectMapper objectMapper;

    public NodeSummaryResponse toSummaryResponse(NodeDO dataObject) {
        NodeSummaryResponse response = new NodeSummaryResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setSource(dataObject.getSource());
        response.setSourceNodeId(dataObject.getSourceNodeId());
        response.setName(dataObject.getName());
        response.setCallsign(dataObject.getCallsign());
        response.setCountry(dataObject.getCountry());
        response.setCity(dataObject.getCity());
        response.setOnlineStatus(dataObject.getOnlineStatus());
        response.setUpdateTime(dataObject.getUpdateTime());
        return response;
    }

    public NodeDetailResponse toDetailResponse(NodeDO dataObject) {
        NodeDetailResponse response = new NodeDetailResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setSource(dataObject.getSource());
        response.setSourceNodeId(dataObject.getSourceNodeId());
        response.setName(dataObject.getName());
        response.setCallsign(dataObject.getCallsign());
        response.setCountry(dataObject.getCountry());
        response.setCity(dataObject.getCity());
        response.setLatitude(dataObject.getLatitude());
        response.setLongitude(dataObject.getLongitude());
        response.setHasValidLocation(dataObject.getHasValidLocation());
        response.setOnlineStatus(dataObject.getOnlineStatus());
        response.setLastSeen(dataObject.getLastSeen());
        response.setUpdateTime(dataObject.getUpdateTime());
        response.setSourceAttributes(parseSourceAttributes(dataObject.getSourceAttributesJson()));
        return response;
    }

    private Map<String, Object> parseSourceAttributes(String sourceAttributesJson) {
        if (sourceAttributesJson == null || sourceAttributesJson.trim().isEmpty()) {
            return Collections.emptyMap();
        }
        try {
            return objectMapper.readValue(sourceAttributesJson, new TypeReference<Map<String, Object>>() { });
        } catch (IOException ex) {
            return Collections.emptyMap();
        }
    }
}
