package com.allstarlink.dashboard.domain.node.service.impl;

import com.allstarlink.dashboard.domain.node.converter.NodeConverter;
import com.allstarlink.dashboard.domain.node.dao.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.domain.node.dao.entity.ArednNodeDO;
import com.allstarlink.dashboard.domain.node.dao.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.domain.node.dao.repository.AllStarLinkNodeRepository;
import com.allstarlink.dashboard.domain.node.dao.repository.ArednNodeRepository;
import com.allstarlink.dashboard.domain.node.dao.repository.BrandMeisterNodeRepository;
import com.allstarlink.dashboard.domain.node.model.request.AllStarLinkNodePageRequest;
import com.allstarlink.dashboard.domain.node.model.request.ArednNodePageRequest;
import com.allstarlink.dashboard.domain.node.model.request.BrandMeisterNodePageRequest;
import com.allstarlink.dashboard.domain.node.model.response.AllStarLinkNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.AllStarLinkNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.model.response.ArednNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.ArednNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.model.response.BrandMeisterNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.BrandMeisterNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.service.NodeService;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * 节点基础查询服务实现。
 *
 * @author Codex
 */
@Service
@RequiredArgsConstructor
public class NodeServiceImpl implements NodeService {

    private final AllStarLinkNodeRepository allStarLinkNodeRepository;

    private final ArednNodeRepository arednNodeRepository;

    private final BrandMeisterNodeRepository brandMeisterNodeRepository;

    private final NodeConverter nodeConverter;

    @Override
    public PageResponse<AllStarLinkNodeSummaryResponse> pageAllStarLinkNodes(AllStarLinkNodePageRequest request) {
        // 1. 先统计总数，避免无数据时继续执行明细查询。
        long total = allStarLinkNodeRepository.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 查询分页明细。
        List<AllStarLinkNodeDO> records = allStarLinkNodeRepository.pageByRequest(request);

        // 3. 统一组装分页结果。
        return buildPageResponse(request.getPageNo(), request.getPageSize(), total, records,
                nodeConverter::toAllStarLinkSummaryResponse);
    }

    @Override
    public AllStarLinkNodeDetailResponse getAllStarLinkNodeDetail(String nodeType, Integer nodeId) {
        // 1. 按复合主键查询详情。
        AllStarLinkNodeDO dataObject = allStarLinkNodeRepository.findByNodeTypeAndNodeId(nodeType, nodeId)
                .orElseThrow(() -> new BusinessException(
                        BaseErrorCode.NOT_FOUND,
                        "AllStarLink node not found: nodeType=" + nodeType + ", nodeId=" + nodeId));

        // 2. 转换为接口返回对象。
        return nodeConverter.toAllStarLinkDetailResponse(dataObject);
    }

    @Override
    public PageResponse<ArednNodeSummaryResponse> pageArednNodes(ArednNodePageRequest request) {
        // 1. 先统计总数，避免无数据时继续执行明细查询。
        long total = arednNodeRepository.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 查询分页明细。
        List<ArednNodeDO> records = arednNodeRepository.pageByRequest(request);

        // 3. 统一组装分页结果。
        return buildPageResponse(request.getPageNo(), request.getPageSize(), total, records,
                nodeConverter::toArednSummaryResponse);
    }

    @Override
    public ArednNodeDetailResponse getArednNodeDetail(String name) {
        // 1. 按节点名称查询详情。
        ArednNodeDO dataObject = arednNodeRepository.findByName(name)
                .orElseThrow(() -> new BusinessException(
                        BaseErrorCode.NOT_FOUND,
                        "AREDN node not found: name=" + name));

        // 2. 转换为接口返回对象。
        return nodeConverter.toArednDetailResponse(dataObject);
    }

    @Override
    public PageResponse<BrandMeisterNodeSummaryResponse> pageBrandMeisterNodes(BrandMeisterNodePageRequest request) {
        // 1. 先统计总数，避免无数据时继续执行明细查询。
        long total = brandMeisterNodeRepository.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 查询分页明细。
        List<BrandMeisterNodeDO> records = brandMeisterNodeRepository.pageByRequest(request);

        // 3. 统一组装分页结果。
        return buildPageResponse(request.getPageNo(), request.getPageSize(), total, records,
                nodeConverter::toBrandMeisterSummaryResponse);
    }

    @Override
    public BrandMeisterNodeDetailResponse getBrandMeisterNodeDetail(Integer deviceType, Long nodeId) {
        // 1. 按设备类型和节点 ID 查询详情。
        BrandMeisterNodeDO dataObject = brandMeisterNodeRepository.findByDeviceTypeAndNodeId(deviceType, nodeId)
                .orElseThrow(() -> new BusinessException(
                        BaseErrorCode.NOT_FOUND,
                        "BrandMeister node not found: deviceType=" + deviceType + ", nodeId=" + nodeId));

        // 2. 转换为接口返回对象。
        return nodeConverter.toBrandMeisterDetailResponse(dataObject);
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
