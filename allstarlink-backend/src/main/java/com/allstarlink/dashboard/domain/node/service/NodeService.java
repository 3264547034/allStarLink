package com.allstarlink.dashboard.domain.node.service;

import com.allstarlink.dashboard.domain.node.model.request.AllStarLinkNodePageRequest;
import com.allstarlink.dashboard.domain.node.model.request.ArednNodePageRequest;
import com.allstarlink.dashboard.domain.node.model.request.BrandMeisterNodePageRequest;
import com.allstarlink.dashboard.domain.node.model.response.AllStarLinkNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.AllStarLinkNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.model.response.ArednNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.ArednNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.model.response.BrandMeisterNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.BrandMeisterNodeSummaryResponse;
import com.allstarlink.dashboard.framework.convention.PageResponse;

/**
 * 节点基础查询服务。
 *
 * <p>当前阶段每个数据源单独查询，不提供统一节点模型聚合查询。</p>
 *
 * @author Codex
 */
public interface NodeService {

    /**
     * 分页查询 AllStarLink 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    PageResponse<AllStarLinkNodeSummaryResponse> pageAllStarLinkNodes(AllStarLinkNodePageRequest request);

    /**
     * 查询 AllStarLink 节点详情。
     *
     * @param nodeType 节点类型
     * @param nodeId 节点 ID
     * @return 节点详情
     */
    AllStarLinkNodeDetailResponse getAllStarLinkNodeDetail(String nodeType, Integer nodeId);

    /**
     * 分页查询 AREDN 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    PageResponse<ArednNodeSummaryResponse> pageArednNodes(ArednNodePageRequest request);

    /**
     * 查询 AREDN 节点详情。
     *
     * @param name 节点名称
     * @return 节点详情
     */
    ArednNodeDetailResponse getArednNodeDetail(String name);

    /**
     * 分页查询 BrandMeister 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    PageResponse<BrandMeisterNodeSummaryResponse> pageBrandMeisterNodes(BrandMeisterNodePageRequest request);

    /**
     * 查询 BrandMeister 节点详情。
     *
     * @param deviceType 设备类型
     * @param nodeId 节点 ID
     * @return 节点详情
     */
    BrandMeisterNodeDetailResponse getBrandMeisterNodeDetail(Integer deviceType, Long nodeId);
}
