package com.allstarlink.dashboard.module.metric.service.impl;

import cn.hutool.core.util.ObjectUtil;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricCardMapper;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDimensionConfDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricCardDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardPageRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardSaveRequest;
import com.allstarlink.dashboard.module.metric.model.response.MetricCardDetailResponse;
import com.allstarlink.dashboard.module.metric.model.response.MetricCardListItemResponse;
import com.allstarlink.dashboard.module.metric.service.MetricCardService;
import com.allstarlink.dashboard.module.metric.support.MetricCardValidator;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;
import com.allstarlink.dashboard.module.metric.support.MetricJsonCodec;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

/**
 * 指标卡服务实现。
 *
 * @author Melody
 */
@Service
public class MetricCardServiceImpl implements MetricCardService {

    private final MetricCardMapper metricCardMapper;

    private final MetricCardValidator metricCardValidator;

    private final MetricJsonCodec metricJsonCodec;

    public MetricCardServiceImpl(MetricCardMapper metricCardMapper,
                                 MetricCardValidator metricCardValidator,
                                 MetricJsonCodec metricJsonCodec) {
        this.metricCardMapper = metricCardMapper;
        this.metricCardValidator = metricCardValidator;
        this.metricJsonCodec = metricJsonCodec;
    }

    @Override
    public PageResponse<MetricCardListItemResponse> list(MetricCardPageRequest request) {
        // 1. 先统计符合条件的指标卡数量，避免无数据时继续执行明细查询。
        long total = metricCardMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页数据，并统一转换为列表响应对象。
        List<MetricCardListItemResponse> records = metricCardMapper.selectPageByRequest(request).stream()
                .map(this::toListItemResponse)
                .collect(Collectors.toList());

        // 3. 最后组装分页结果，保持接口输出结构统一。
        PageResponse<MetricCardListItemResponse> response = new PageResponse<MetricCardListItemResponse>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records);
        return response;
    }

    @Override
    public Long create(MetricCardSaveRequest request) {
        // 1. 先校验绑定指标和卡片配置，确保卡片定义符合指标类型约束。
        metricCardValidator.validateForSave(request);
        MetricCardDO metricCard = buildMetricCardDO(null, request);

        // 2. 再执行新增并返回主键，便于后续页面编排继续引用。
        metricCardMapper.insert(metricCard);
        return metricCard.getId();
    }

    @Override
    public void update(Long id, MetricCardSaveRequest request) {
        // 1. 先校验目标卡片是否存在，并验证最新绑定配置。
        MetricCardDO existingMetricCard = requireMetricCard(id);
        metricCardValidator.validateForSave(request);
        MetricCardDO metricCard = buildMetricCardDO(existingMetricCard.getId(), request);

        // 2. 再覆盖更新指标卡，保持新增和更新的字段转换逻辑一致。
        metricCardMapper.updateById(metricCard);
    }

    @Override
    public MetricCardDetailResponse detail(Long id) {
        // 1. 先查询指标卡定义，统一处理不存在和已删除场景。
        MetricCardDO metricCard = requireMetricCard(id);

        // 2. 再将 JSON 字段还原为结构化响应对象。
        return toDetailResponse(metricCard);
    }

    @Override
    public void delete(Long id) {
        // 1. 先校验指标卡是否存在，避免重复删除无效数据。
        requireMetricCard(id);

        // 2. 再执行逻辑删除，保留历史配置记录。
        metricCardMapper.logicDeleteById(id);
    }

    private MetricCardDO requireMetricCard(Long id) {
        MetricCardDO metricCard = metricCardMapper.selectById(id);
        if (metricCard == null || (metricCard.getDelFlag() != null && metricCard.getDelFlag().intValue() == 1)) {
            throw new BusinessException(MetricErrorCode.METRIC_CARD_NOT_FOUND, "metric card not found: " + id);
        }
        return metricCard;
    }

    private MetricCardDO buildMetricCardDO(Long id, MetricCardSaveRequest request) {
        // 1. 先统一完成请求对象到持久化对象的转换，收敛 JSON 序列化和默认值逻辑。
        MetricCardDO metricCard = new MetricCardDO();
        metricCard.setId(id);
        metricCard.setSourceConfig(request.getSourceConfig());
        metricCard.setName(request.getName());
        metricCard.setNameZh(request.getNameZh());
        metricCard.setMetricId(request.getMetricId());
        metricCard.setDimensionConf(metricJsonCodec.toJson(request.getDimensionConf()));
        metricCard.setFilterConfig(metricJsonCodec.toJson(request.getFilterConfig()));
        metricCard.setDescription(request.getDescription());
        metricCard.setStatus(ObjectUtil.defaultIfNull(request.getStatus(), 1));
        metricCard.setDelFlag(0);
        metricCard.setDateCondition(Boolean.TRUE.equals(request.getHasDateCondition())
                ? metricJsonCodec.toJson(request.getDateCondition())
                : null);
        metricCard.setHasDateCondition(Boolean.TRUE.equals(request.getHasDateCondition()) ? 1 : 0);

        // 2. 构造完成后返回给新增或更新流程复用。
        return metricCard;
    }

    private MetricCardDetailResponse toDetailResponse(MetricCardDO metricCard) {
        // 1. 先映射基础标量字段，再恢复 JSON 配置字段。
        MetricCardDetailResponse response = new MetricCardDetailResponse();
        response.setId(metricCard.getId());
        response.setSourceConfig(metricCard.getSourceConfig());
        response.setName(metricCard.getName());
        response.setNameZh(metricCard.getNameZh());
        response.setMetricId(metricCard.getMetricId());
        response.setDimensionConf(metricJsonCodec.readObject(metricCard.getDimensionConf(), MetricDimensionConfDto.class));
        response.setFilterConfig(metricJsonCodec.readObject(metricCard.getFilterConfig(), MetricFilterConfigDto.class));
        response.setDescription(metricCard.getDescription());
        response.setStatus(metricCard.getStatus());
        response.setDelFlag(metricCard.getDelFlag());
        response.setDateCondition(metricJsonCodec.readObject(metricCard.getDateCondition(), MetricDateConditionDto.class));
        response.setHasDateCondition(metricCard.getHasDateCondition() != null && metricCard.getHasDateCondition().intValue() == 1);
        response.setCreateTime(metricCard.getCreateTime());
        response.setUpdateTime(metricCard.getUpdateTime());

        // 2. 映射完成后直接返回给控制层。
        return response;
    }

    private MetricCardListItemResponse toListItemResponse(MetricCardDO metricCard) {
        MetricCardListItemResponse response = new MetricCardListItemResponse();
        response.setId(metricCard.getId());
        response.setName(metricCard.getName());
        response.setNameZh(metricCard.getNameZh());
        response.setMetricId(metricCard.getMetricId());
        response.setHasDateCondition(metricCard.getHasDateCondition() != null && metricCard.getHasDateCondition().intValue() == 1);
        response.setDescription(metricCard.getDescription());
        response.setStatus(metricCard.getStatus());
        response.setCreateTime(metricCard.getCreateTime());
        response.setUpdateTime(metricCard.getUpdateTime());
        return response;
    }
}
