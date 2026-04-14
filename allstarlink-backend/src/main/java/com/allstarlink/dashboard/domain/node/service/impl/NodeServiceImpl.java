package com.allstarlink.dashboard.domain.node.service.impl;

import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;
import com.allstarlink.dashboard.domain.node.model.response.NodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.NodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.service.NodeService;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import org.springframework.stereotype.Service;

@Service
public class NodeServiceImpl implements NodeService {

    @Override
    public PageResponse<NodeSummaryResponse> pageNodes(NodePageRequest request) {
        return PageResponse.empty(request.getPageNo(), request.getPageSize());
    }

    @Override
    public NodeDetailResponse getNodeDetail(Long nodeId) {
        NodeDetailResponse response = new NodeDetailResponse();
        response.setNodeId(nodeId);
        response.setMessage("Node detail will be implemented after the unified model and storage layer are connected.");
        return response;
    }
}
