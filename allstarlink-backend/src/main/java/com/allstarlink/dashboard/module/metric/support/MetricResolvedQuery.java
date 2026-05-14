package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSortDto;
import lombok.Data;

import java.util.List;

/**
 * 指标执行前归一化后的查询上下文。
 *
 * @author Melody
 */
@Data
public class MetricResolvedQuery {

    private List<Long> dimensionFieldIds;
    private MetricFilterConfigDto filterConfig;
    private MetricDateConditionDto dateCondition;
    private List<MetricSortDto> sorts;
    private Integer limit;
}
