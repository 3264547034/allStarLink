package com.allstarlink.dashboard.module.node.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.node.model.response.NodeDetailInfo;
import com.allstarlink.dashboard.module.node.service.NodeDetailInfoService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

/**
 * 节点详细信息控制器。
 */
@RestController
@RequestMapping("/v1/nodes")
@RequiredArgsConstructor
public class NodeDetailInfoController {

    private final NodeDetailInfoService nodeDetailInfoService;

    /**
     * 获取节点详细信息。
     *
     * @param source 数据源（allstarlink/aredn/brandmeister）
     * @param nodeId 节点 ID
     * @return 节点详细信息
     */
    @GetMapping("/info/{source}/{nodeId}")
    public Result<? extends NodeDetailInfo> getNodeInfo(
            @PathVariable String source,
            @PathVariable String nodeId
    ) {
        NodeDetailInfo response = nodeDetailInfoService.getNodeDetailInfo(source, nodeId);
        return Results.success(response);
    }
}
