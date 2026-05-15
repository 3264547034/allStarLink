package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.util.ObjectUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDimensionConfDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterItemDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardSaveRequest;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * 指标卡校验器。
 *
 * @author Melody
 */
@Component
public class MetricCardValidator {

    private final MetricDefinitionValidator metricDefinitionValidator;

    private final MetaFieldMapper metaFieldMapper;

    private final MetricConditionResolver metricConditionResolver;

    public MetricCardValidator(MetricDefinitionValidator metricDefinitionValidator,
                               MetaFieldMapper metaFieldMapper,
                               MetricConditionResolver metricConditionResolver) {
        this.metricDefinitionValidator = metricDefinitionValidator;
        this.metaFieldMapper = metaFieldMapper;
        this.metricConditionResolver = metricConditionResolver;
    }

    public MetricDO validateForSave(MetricCardSaveRequest request) {
        // 1. 先校验绑定指标是否可用，并按指标类型切换卡片规则。
        MetricDO metric = metricDefinitionValidator.getAvailableMetric(request.getMetricId());
        MetricTypeEnum metricType = MetricTypeEnum.fromCode(metric.getType());
        if (MetricTypeEnum.SQL_METRICS == metricType) {
            validateSqlMetricCard(request);
            return metric;
        }

        // 2. 再校验维度和日期修饰约束，确保卡片配置可执行。
        validateDimensionFields(request.getDimensionConf());
        validateFilterFields(request.getFilterConfig(), request.getDateCondition());
        validateDateConstraint(metric, request.getDateCondition(), request.getHasDateCondition());
        return metric;
    }

    private void validateSqlMetricCard(MetricCardSaveRequest request) {
        // 1. SQL 指标卡只允许保存展示配置，不允许叠加查询维度和条件。
        if (ObjectUtil.isNotNull(request.getDimensionConf())
                || ObjectUtil.isNotNull(request.getFilterConfig())
                || ObjectUtil.isNotNull(request.getDateCondition())
                || Boolean.TRUE.equals(request.getHasDateCondition())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                    "sql metric card does not support dimension/filter/date condition");
        }

        // 2. 约束通过后直接返回，由调用方继续完成保存。
    }

    private void validateDimensionFields(MetricDimensionConfDto dimensionConf) {
        // 1. 未配置维度时直接跳过，允许卡片只展示指标单值。
        List<Long> dimensionFieldIds = metricConditionResolver.extractDimensionFieldIds(dimensionConf);
        if (CollUtil.isEmpty(dimensionFieldIds)) {
            return;
        }

        // 2. 有维度时要求全部能在元数据字段表中查到。
        if (CollUtil.size(metaFieldMapper.selectByIds(dimensionFieldIds)) != CollUtil.size(dimensionFieldIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric card dimensions not found completely");
        }
    }

    private void validateDateConstraint(MetricDO metric, MetricDateConditionDto dateCondition, Boolean hasDateCondition) {
        // 1. 带固定时间范围的派生指标不允许再被卡片层追加时间范围修饰。
        if (MetricTypeEnum.DERIVED_METRICS == MetricTypeEnum.fromCode(metric.getType())
                && metric.getHasDateCondition() != null
                && metric.getHasDateCondition().intValue() == 1
                && (Boolean.TRUE.equals(hasDateCondition) || ObjectUtil.isNotNull(dateCondition))) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                    "derived metric with date condition cannot be decorated by metric card date condition");
        }

        // 2. 打开卡片时间开关时必须同步提供时间配置。
        if (Boolean.TRUE.equals(hasDateCondition) && dateCondition == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                    "metric card dateCondition is required when hasDateCondition is true");
        }
    }

    private void validateFilterFields(MetricFilterConfigDto filterConfig, MetricDateConditionDto dateCondition) {
        // 1. 先收集卡片过滤和时间条件中引用的字段 ID，统一校验存在性。
        List<Long> fieldIds = CollUtil.newArrayList();
        if (filterConfig != null && CollUtil.isNotEmpty(filterConfig.getFilter())) {
            for (MetricFilterItemDto filterNode : filterConfig.getFilter()) {
                if (filterNode != null && filterNode.getFieldId() != null) {
                    fieldIds.add(filterNode.getFieldId());
                }
            }
        }
        if (dateCondition != null && dateCondition.getFieldId() != null) {
            fieldIds.add(dateCondition.getFieldId());
        }
        if (CollUtil.isEmpty(fieldIds)) {
            return;
        }

        // 2. 再要求全部字段都能在元数据字段表中查到，避免卡片配置引用脏数据。
        if (CollUtil.size(metaFieldMapper.selectByIds(fieldIds)) != CollUtil.size(fieldIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric card filter/date fields not found completely");
        }
    }
}
