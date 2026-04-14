package com.allstarlink.dashboard.domain.node.controller;

import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;
import com.allstarlink.dashboard.domain.node.model.response.NodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.NodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.service.NodeService;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/nodes")
public class NodeController {

    private final NodeService nodeService;

    @GetMapping
    public Result<PageResponse<NodeSummaryResponse>> page(@Valid NodePageRequest request) {
        return Results.success(nodeService.pageNodes(request));
    }

    @GetMapping("/detail")
    public Result<NodeDetailResponse> detail(@RequestParam String source,
                                             @RequestParam String sourceNodeId) {
        return Results.success(nodeService.getNodeDetail(source, sourceNodeId));
    }
}
