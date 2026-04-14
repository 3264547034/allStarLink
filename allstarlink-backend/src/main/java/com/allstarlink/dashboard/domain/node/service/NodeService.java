package com.allstarlink.dashboard.domain.node.service;

import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;
import com.allstarlink.dashboard.domain.node.model.response.NodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.NodeSummaryResponse;
import com.allstarlink.dashboard.framework.convention.PageResponse;

public interface NodeService {

    PageResponse<NodeSummaryResponse> pageNodes(NodePageRequest request);

    NodeDetailResponse getNodeDetail(String source, String sourceNodeId);
}
