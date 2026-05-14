package com.allstarlink.dashboard.module.node.service.impl;

import com.allstarlink.dashboard.module.node.converter.NodeConverter;
import com.allstarlink.dashboard.module.node.model.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.module.node.model.entity.ArednNodeDO;
import com.allstarlink.dashboard.module.node.model.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.module.node.mapper.AllStarLinkNodeMapper;
import com.allstarlink.dashboard.module.node.mapper.ArednNodeMapper;
import com.allstarlink.dashboard.module.node.mapper.BrandMeisterNodeMapper;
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
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.Arrays;
import java.util.List;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * 节点基础查询服务实现。
 *
 * @author Melody
 */
@Service
@RequiredArgsConstructor
public class NodeServiceImpl implements NodeService {

    private final AllStarLinkNodeMapper allStarLinkNodeMapper;

    private final ArednNodeMapper arednNodeMapper;

    private final BrandMeisterNodeMapper brandMeisterNodeMapper;

    private final NodeConverter nodeConverter;

    @Override
    public PageResponse<AllStarLinkNodeSummaryResponse> pageAllStarLinkNodes(AllStarLinkNodePageRequest request) {
        // 1. 先统计总数，避免无数据时继续执行明细查询。
        long total = allStarLinkNodeMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 查询分页明细。
        List<AllStarLinkNodeDO> records = allStarLinkNodeMapper.selectPageByRequest(request);

        // 3. 统一组装分页结果。
        return buildPageResponse(request.getPageNo(), request.getPageSize(), total, records,
                nodeConverter::toAllStarLinkSummaryResponse);
    }

    @Override
    public ASLNodeDetailVo getAllStarLinkNodeDetail(String nodeType, Integer nodeId) {
        // 1. 按复合主键查询详情。
        AllStarLinkNodeDO dataObject = allStarLinkNodeMapper.selectByNodeTypeAndNodeId(nodeType, nodeId);
        if (dataObject == null) {
            throw new BusinessException(
                    BaseErrorCode.NOT_FOUND,
                    "AllStarLink node not found: nodeType=" + nodeType + ", nodeId=" + nodeId);
        }

        // 2. 转换为接口返回对象。
        return nodeConverter.toAllStarLinkDetailResponse(dataObject);
    }

    @Override
    public PageResponse<ArednNodeSummaryVo> pageArednNodes(ArednNodePageRequest request) {
        // 1. 先统计总数，避免无数据时继续执行明细查询。
        long total = arednNodeMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 查询分页明细。
        List<ArednNodeDO> records = arednNodeMapper.selectPageByRequest(request);

        // 3. 统一组装分页结果。
        return buildPageResponse(request.getPageNo(), request.getPageSize(), total, records,
                nodeConverter::toArednSummaryResponse);
    }

    @Override
    public ArednNodeDetailVo getArednNodeDetail(String name) {
        // 1. 按节点名称查询详情。
        ArednNodeDO dataObject = arednNodeMapper.selectByName(name);
        if (dataObject == null) {
            throw new BusinessException(
                    BaseErrorCode.NOT_FOUND,
                    "AREDN node not found: name=" + name);
        }

        // 2. 转换为接口返回对象。
        return nodeConverter.toArednDetailResponse(dataObject);
    }

    @Override
    public PageResponse<BrandMeisterNodeSummaryResponse> pageBrandMeisterNodes(BrandMeisterNodePageRequest request) {
        // 1. 先统计总数，避免无数据时继续执行明细查询。
        long total = brandMeisterNodeMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 查询分页明细。
        List<BrandMeisterNodeDO> records = brandMeisterNodeMapper.selectPageByRequest(request);

        // 3. 统一组装分页结果。
        return buildPageResponse(request.getPageNo(), request.getPageSize(), total, records,
                nodeConverter::toBrandMeisterSummaryResponse);
    }

    @Override
    public BrandMeisterNodeDetailResponse getBrandMeisterNodeDetail(Integer deviceType, Long nodeId) {
        // 1. 按设备类型和节点 ID 查询详情。
        BrandMeisterNodeDO dataObject = brandMeisterNodeMapper.selectByDeviceTypeAndNodeId(deviceType, nodeId);
        if (dataObject == null) {
            throw new BusinessException(
                    BaseErrorCode.NOT_FOUND,
                    "BrandMeister node not found: deviceType=" + deviceType + ", nodeId=" + nodeId);
        }

        // 2. 转换为接口返回对象。
        return nodeConverter.toBrandMeisterDetailResponse(dataObject);
    }

    @Override
    public List<NodeSourceOverviewResponse> getDataSourceOverview() {
        // 1. 查询三大数据源的节点总数和在线节点数。
        long aslTotal = allStarLinkNodeMapper.countTotal();
        long aslOnline = allStarLinkNodeMapper.countOnline();
        long arednTotal = arednNodeMapper.countTotal();
        long arednOnline = arednNodeMapper.countOnline();
        long bmTotal = brandMeisterNodeMapper.countTotal();
        long bmOnline = brandMeisterNodeMapper.countOnline();

        // 2. 组装概览结果，计算在线节点率。
        return Arrays.asList(
                buildOverview("ALLSTARLINK", "AllStarLink", aslTotal, aslOnline),
                buildOverview("AREDN", "AREDN", arednTotal, arednOnline),
                buildOverview("BRANDMEISTER", "BrandMeister", bmTotal, bmOnline)
        );
    }

    /**
     * 构建单个数据源的节点概览。
     *
     * @param source 数据源枚举名
     * @param sourceZh 数据源中文名
     * @param totalNodes 总节点数
     * @param onlineNodes 在线节点数
     * @return 节点概览
     */
    private NodeSourceOverviewResponse buildOverview(String source, String sourceZh,
                                                     long totalNodes, long onlineNodes) {
        double onlineRate = totalNodes > 0 ? (double) onlineNodes / totalNodes : 0.0;
        // 保留 4 位小数
        onlineRate = Math.round(onlineRate * 10000.0) / 10000.0;
        return new NodeSourceOverviewResponse(source, sourceZh, totalNodes, onlineNodes, onlineRate);
    }

    /**
     * 组装分页响应。
     *
     * @param pageNo 页码
     * @param pageSize 每页大小
     * @param total 总记录数
     * @param records 当前页记录
     * @param converter 列表对象转换器
     * @param <T> 数据对象类型
     * @param <R> 返回对象类型
     * @return 分页结果
     */
    private <T, R> PageResponse<R> buildPageResponse(long pageNo,
                                                     long pageSize,
                                                     long total,
                                                     List<T> records,
                                                     Function<T, R> converter) {
        PageResponse<R> response = new PageResponse<R>();
        response.setPageNo(pageNo);
        response.setPageSize(pageSize);
        response.setTotal(total);
        response.setRecords(records.stream().map(converter).collect(Collectors.toList()));
        return response;
    }
}
