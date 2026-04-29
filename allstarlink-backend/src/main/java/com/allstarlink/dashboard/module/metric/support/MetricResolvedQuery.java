package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import lombok.Data;

import java.util.List;

/**
 * 指标执行前归一化后的查询上下文。
 *
 * @author Codex
 */
@Data
public class MetricResolvedQuery {

    private List<Long> dimensionFieldIds;
    private MetricFilterConfigDto filterConfig;
    private MetricDateConditionDto dateCondition;
}
