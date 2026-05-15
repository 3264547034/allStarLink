package com.allstarlink.dashboard.module.metric.model.request;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSortDto;
import lombok.Data;

import javax.validation.constraints.NotNull;
import java.util.List;

/**
 * 指标卡查询请求。
 *
 * @author Melody
 */
@Data
public class MetricCardExecuteRequest {

    @NotNull(message = "metricCardId cannot be null")
    private Long metricCardId;

    private List<Long> dimensionFieldIds;

    private MetricFilterConfigDto filterConfig;

    private MetricDateConditionDto dateCondition;

    private List<MetricSortDto> sorts;

    private Integer limit;
}
