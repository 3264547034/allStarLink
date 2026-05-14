package com.allstarlink.dashboard.module.metric.model.response;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDimensionConfDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 指标卡详情响应。
 *
 * @author Melody
 */
@Data
public class MetricCardDetailResponse {

    private Long id;
    private String sourceConfig;
    private String name;
    private String nameZh;
    private Long metricId;
    private MetricDimensionConfDto dimensionConf;
    private MetricFilterConfigDto filterConfig;
    private String description;
    private Integer status;
    private Integer delFlag;
    private MetricDateConditionDto dateCondition;
    private Boolean hasDateCondition;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
