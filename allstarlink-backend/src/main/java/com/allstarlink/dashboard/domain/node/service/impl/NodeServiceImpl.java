package com.allstarlink.dashboard.domain.node.service.impl;

import com.allstarlink.dashboard.domain.node.converter.NodeConverter;
import com.allstarlink.dashboard.domain.node.dao.entity.NodeDO;
import com.allstarlink.dashboard.domain.node.dao.repository.NodeRepository;
import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;
import com.allstarlink.dashboard.domain.node.model.response.NodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.NodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.service.NodeService;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class NodeServiceImpl implements NodeService {

    private final NodeRepository nodeRepository;

    private final NodeConverter nodeConverter;

    @Override
    public PageResponse<NodeSummaryResponse> pageNodes(NodePageRequest request) {
        long total = nodeRepository.countByRequest(request);
        List<NodeDO> records = nodeRepository.pageByRequest(request);

        PageResponse<NodeSummaryResponse> response = new PageResponse<NodeSummaryResponse>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records.stream()
                .map(nodeConverter::toSummaryResponse)
                .collect(Collectors.toList()));
        return response;
    }

    @Override
    public NodeDetailResponse getNodeDetail(String source, String sourceNodeId) {
        NodeDO dataObject = nodeRepository.findBySourceAndSourceNodeId(source, sourceNodeId)
                .orElseThrow(() -> new BusinessException(BaseErrorCode.NOT_FOUND,
                        "Node not found: source=" + source + ", sourceNodeId=" + sourceNodeId));
        return nodeConverter.toDetailResponse(dataObject);
    }
}
