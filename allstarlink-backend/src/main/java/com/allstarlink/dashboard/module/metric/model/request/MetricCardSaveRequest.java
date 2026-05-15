package com.allstarlink.dashboard.module.metric.model.request;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDimensionConfDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import lombok.Data;

import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotNull;

/**
 * 指标卡保存请求。
 *
 * @author Melody
 */
@Data
public class MetricCardSaveRequest {

    private String sourceConfig;

    @NotBlank(message = "name cannot be blank")
    private String name;

    private String nameZh;

    @NotNull(message = "metricId cannot be null")
    private Long metricId;

    private MetricDimensionConfDto dimensionConf;

    private MetricFilterConfigDto filterConfig;

    private String description;

    private Integer status;

    private MetricDateConditionDto dateCondition;

    private Boolean hasDateCondition;
}
