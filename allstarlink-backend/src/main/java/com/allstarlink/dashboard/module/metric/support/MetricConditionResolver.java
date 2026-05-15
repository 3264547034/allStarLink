package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.util.ObjectUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDimensionConfDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDimensionItemDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterItemDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricCardDO;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardExecuteRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricExecuteRequest;
import org.springframework.stereotype.Component;

import java.util.Collections;
import java.util.List;

/**
 * 指标条件归并器。
 *
 * @author Melody
 */
@Component
public class MetricConditionResolver {

    private final MetricJsonCodec metricJsonCodec;

    public MetricConditionResolver(MetricJsonCodec metricJsonCodec) {
        this.metricJsonCodec = metricJsonCodec;
    }

    public MetricResolvedQuery resolveForMetric(MetricDO metric, MetricExecuteRequest request) {
        // 1. SQL 指标不支持维度、过滤和时间归并，直接返回空查询上下文。
        if (MetricTypeEnum.SQL_METRICS == MetricTypeEnum.fromCode(metric.getType())) {
            return new MetricResolvedQuery();
        }

        // 2. 非 SQL 指标按”指标默认值 + 运行时请求”归并，形成统一执行上下文。
        MetricResolvedQuery resolvedQuery = new MetricResolvedQuery();
        resolvedQuery.setDimensionFieldIds(CollUtil.emptyIfNull(request.getDimensionFieldIds()));
        resolvedQuery.setFilterConfig(mergeFilterConfig(
                metricJsonCodec.readObject(metric.getFilterConfig(), MetricFilterConfigDto.class),
                request.getFilterConfig()));
        resolvedQuery.setDateCondition(resolveDateCondition(metric,
                metricJsonCodec.readObject(metric.getDateCondition(), MetricDateConditionDto.class),
                null,
                request.getDateCondition()));
        resolvedQuery.setSorts(request.getSorts());
        resolvedQuery.setLimit(request.getLimit());
        return resolvedQuery;
    }

    public MetricResolvedQuery resolveForCard(MetricDO metric, MetricCardDO card, MetricCardExecuteRequest request) {
        // 1. SQL 指标卡不支持维度、过滤和时间修饰，只保留原始 SQL 展示语义。
        if (MetricTypeEnum.SQL_METRICS == MetricTypeEnum.fromCode(metric.getType())) {
            assertSqlCardRequestEmpty(request);
            return new MetricResolvedQuery();
        }

        // 2. 非 SQL 指标卡按”指标默认值 + 卡片默认值 + 运行时请求”归并查询条件。
        MetricResolvedQuery resolvedQuery = new MetricResolvedQuery();
        List<Long> requestDimensions = CollUtil.emptyIfNull(request.getDimensionFieldIds());
        resolvedQuery.setDimensionFieldIds(CollUtil.isNotEmpty(requestDimensions)
                ? requestDimensions
                : extractDimensionFieldIds(metricJsonCodec.readObject(card.getDimensionConf(), MetricDimensionConfDto.class)));
        resolvedQuery.setFilterConfig(mergeFilterConfig(
                metricJsonCodec.readObject(metric.getFilterConfig(), MetricFilterConfigDto.class),
                metricJsonCodec.readObject(card.getFilterConfig(), MetricFilterConfigDto.class),
                request.getFilterConfig()));
        resolvedQuery.setDateCondition(resolveDateCondition(metric,
                metricJsonCodec.readObject(metric.getDateCondition(), MetricDateConditionDto.class),
                hasDateCondition(card.getHasDateCondition())
                        ? metricJsonCodec.readObject(card.getDateCondition(), MetricDateConditionDto.class)
                        : null,
                request.getDateCondition()));
        resolvedQuery.setSorts(request.getSorts());
        resolvedQuery.setLimit(request.getLimit());
        return resolvedQuery;
    }

    public MetricResolvedQuery resolveForNestedMetric(MetricDO metric, MetricResolvedQuery inheritedQuery) {
        // 1. SQL 指标的嵌套执行保持原始行为，不继承外层修饰条件。
        if (MetricTypeEnum.SQL_METRICS == MetricTypeEnum.fromCode(metric.getType())) {
            return new MetricResolvedQuery();
        }

        // 2. 其它类型按“当前指标默认值 + 外层继承条件”再做一次归并。
        MetricResolvedQuery resolvedQuery = new MetricResolvedQuery();
        resolvedQuery.setDimensionFieldIds(inheritedQuery == null
                ? Collections.<Long>emptyList()
                : inheritedQuery.getDimensionFieldIds());
        resolvedQuery.setFilterConfig(mergeFilterConfig(
                metricJsonCodec.readObject(metric.getFilterConfig(), MetricFilterConfigDto.class),
                inheritedQuery == null ? null : inheritedQuery.getFilterConfig()));
        resolvedQuery.setDateCondition(resolveDateCondition(metric,
                metricJsonCodec.readObject(metric.getDateCondition(), MetricDateConditionDto.class),
                null,
                inheritedQuery == null ? null : inheritedQuery.getDateCondition()));
        return resolvedQuery;
    }

    public List<Long> extractDimensionFieldIds(MetricDimensionConfDto dimensionConf) {
        // 1. 未配置维度时直接返回空集合，简化调用方逻辑。
        if (dimensionConf == null || CollUtil.isEmpty(dimensionConf.getDimension())) {
            return Collections.emptyList();
        }

        // 2. 按约定结构提取 dimension 数组中的 fieldId 列表。
        List<Long> fieldIds = CollUtil.newArrayList();
        for (MetricDimensionItemDto item : dimensionConf.getDimension()) {
            if (item != null && item.getFieldId() != null) {
                fieldIds.add(item.getFieldId());
            }
        }
        return fieldIds;
    }

    private MetricFilterConfigDto mergeFilterConfig(MetricFilterConfigDto... filterConfigs) {
        // 1. 先统一汇总各层 filter 数组，保持默认过滤与运行时过滤的叠加语义。
        List<MetricFilterItemDto> mergedFilters = CollUtil.newArrayList();
        if (filterConfigs != null) {
            for (MetricFilterConfigDto filterConfig : filterConfigs) {
                if (filterConfig == null || CollUtil.isEmpty(filterConfig.getFilter())) {
                    continue;
                }
                mergedFilters.addAll(filterConfig.getFilter());
            }
        }

        // 2. 如果最终没有任何过滤项则返回 null，否则包装为统一 filter_config 结构。
        if (CollUtil.isEmpty(mergedFilters)) {
            return null;
        }
        MetricFilterConfigDto filterConfig = new MetricFilterConfigDto();
        filterConfig.setFilter(mergedFilters);
        return filterConfig;
    }

    private MetricDateConditionDto resolveDateCondition(MetricDO metric,
                                                        MetricDateConditionDto metricDateCondition,
                                                        MetricDateConditionDto cardDateCondition,
                                                        MetricDateConditionDto requestDateCondition) {
        // 1. 对带固定时间范围的派生指标执行互斥校验，避免重复时间裁剪。
        if (MetricTypeEnum.DERIVED_METRICS == MetricTypeEnum.fromCode(metric.getType())
                && hasDateCondition(metric.getHasDateCondition())
                && (cardDateCondition != null || requestDateCondition != null)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                    "derived metric with date condition cannot be decorated by another date condition");
        }

        // 2. 非互斥场景按“运行时 > 卡片 > 指标默认值”选择最终时间范围。
        if (requestDateCondition != null) {
            return requestDateCondition;
        }
        if (cardDateCondition != null) {
            return cardDateCondition;
        }
        return hasDateCondition(metric.getHasDateCondition()) ? metricDateCondition : null;
    }

    private void assertSqlCardRequestEmpty(MetricCardExecuteRequest request) {
        // 1. SQL 指标卡不允许运行时补充维度、过滤和时间条件，避免偏离“原始 SQL 展示”约束。
        if (CollUtil.isNotEmpty(request.getDimensionFieldIds())
                || ObjectUtil.isNotNull(request.getFilterConfig())
                || ObjectUtil.isNotNull(request.getDateCondition())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                    "sql metric card does not support dimensions, filters or date condition");
        }
    }

    private boolean hasDateCondition(Integer hasDateCondition) {
        return hasDateCondition != null && hasDateCondition.intValue() == 1;
    }
}
