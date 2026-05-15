package com.allstarlink.dashboard.module.node.controller;

import com.allstarlink.dashboard.module.node.model.req.AllStarLinkNodePageRequest;
import com.allstarlink.dashboard.module.node.model.req.ArednNodePageRequest;
import com.allstarlink.dashboard.module.node.model.req.BrandMeisterNodePageRequest;
import com.allstarlink.dashboard.module.node.model.vo.ASLNodeDetailVo;
import com.allstarlink.dashboard.module.node.model.vo.AllStarLinkNodeSummaryResponse;
import com.allstarlink.dashboard.module.node.model.vo.ArednNodeDetailVo;
import com.allstarlink.dashboard.module.node.model.vo.ArednNodeSummaryVo;
import com.allstarlink.dashboard.module.node.model.vo.BrandMeisterNodeDetailResponse;
import com.allstarlink.dashboard.module.node.model.vo.BrandMeisterNodeSummaryResponse;
import com.allstarlink.dashboard.module.node.model.vo.NodeSourceOverviewResponse;
import com.allstarlink.dashboard.module.node.service.NodeService;

import java.util.List;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

/**
 * 节点基础查询控制器。
 *
 * <p>当前阶段仅提供单数据源查询能力，不提供跨源聚合查询。</p>
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/nodes")
public class NodeController {

    private final NodeService nodeService;

    /**
     * 分页查询 AllStarLink 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    @GetMapping("/allstarlink")
    public Result<PageResponse<AllStarLinkNodeSummaryResponse>> pageAllStarLinkNodes(
            @Valid AllStarLinkNodePageRequest request) {
        return Results.success(nodeService.pageAllStarLinkNodes(request));
    }

    /**
     * 查询 AllStarLink 节点详情。
     *
     * @param nodeType 节点类型
     * @param nodeId 节点 ID
     * @return 节点详情
     */
    @GetMapping("/allstarlink/{nodeType}/{nodeId}")
    public Result<ASLNodeDetailVo> getAllStarLinkNodeDetail(@PathVariable String nodeType,
                                                            @PathVariable Integer nodeId) {
        return Results.success(nodeService.getAllStarLinkNodeDetail(nodeType, nodeId));
    }

    /**
     * 分页查询 AREDN 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    @GetMapping("/aredn")
    public Result<PageResponse<ArednNodeSummaryVo>> pageArednNodes(@Valid ArednNodePageRequest request) {
        return Results.success(nodeService.pageArednNodes(request));
    }

    /**
     * 查询 AREDN 节点详情。
     *
     * @param name 节点名称
     * @return 节点详情
     */
    @GetMapping("/aredn/{name}")
    public Result<ArednNodeDetailVo> getArednNodeDetail(@PathVariable String name) {
        return Results.success(nodeService.getArednNodeDetail(name));
    }

    /**
     * 分页查询 BrandMeister 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    @GetMapping("/brandmeister")
    public Result<PageResponse<BrandMeisterNodeSummaryResponse>> pageBrandMeisterNodes(
            @Valid BrandMeisterNodePageRequest request) {
        return Results.success(nodeService.pageBrandMeisterNodes(request));
    }

    /**
     * 查询 BrandMeister 节点详情。
     *
     * @param deviceType 设备类型
     * @param nodeId 节点 ID
     * @return 节点详情
     */
    @GetMapping("/brandmeister/{deviceType}/{nodeId}")
    public Result<BrandMeisterNodeDetailResponse> getBrandMeisterNodeDetail(@PathVariable Integer deviceType,
                                                                             @PathVariable Long nodeId) {
        return Results.success(nodeService.getBrandMeisterNodeDetail(deviceType, nodeId));
    }

    /**
     * 获取三大数据源的节点概览。
     *
     * <p>返回各数据源的总节点数、在线节点数和在线节点率。</p>
     *
     * @return 数据源节点概览列表
     */
    @GetMapping("/datasource-overview")
    public Result<List<NodeSourceOverviewResponse>> getDataSourceOverview() {
        return Results.success(nodeService.getDataSourceOverview());
    }
}
