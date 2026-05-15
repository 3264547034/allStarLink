package com.allstarlink.dashboard.module.metric.model.request;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSortDto;
import lombok.Data;

import javax.validation.constraints.NotNull;
import java.util.List;

/**
 * 指标查询请求。
 *
 * @author Melody
 */
@Data
public class MetricExecuteRequest {

    @NotNull(message = "metricId cannot be null")
    private Long metricId;

    private List<Long> dimensionFieldIds;

    private MetricFilterConfigDto filterConfig;

    private MetricDateConditionDto dateCondition;

    private List<MetricSortDto> sorts;

    private Integer limit;
}
