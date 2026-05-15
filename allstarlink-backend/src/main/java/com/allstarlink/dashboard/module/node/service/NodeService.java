package com.allstarlink.dashboard.module.node.service;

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
import com.allstarlink.dashboard.framework.convention.PageResponse;

import java.util.List;

/**
 * 节点基础查询服务。
 *
 * <p>当前阶段每个数据源单独查询，不提供统一节点模型聚合查询。</p>
 *
 * @author Melody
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
    ASLNodeDetailVo getAllStarLinkNodeDetail(String nodeType, Integer nodeId);

    /**
     * 分页查询 AREDN 节点。
     *
     * @param request 分页和筛选参数
     * @return 节点分页结果
     */
    PageResponse<ArednNodeSummaryVo> pageArednNodes(ArednNodePageRequest request);

    /**
     * 查询 AREDN 节点详情。
     *
     * @param name 节点名称
     * @return 节点详情
     */
    ArednNodeDetailVo getArednNodeDetail(String name);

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

    /**
     * 获取三大数据源的节点概览数据。
     *
     * <p>返回各数据源的总节点数、在线节点数和在线节点率。</p>
     *
     * @return 数据源节点概览列表
     */
    List<NodeSourceOverviewResponse> getDataSourceOverview();
}
