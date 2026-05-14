package com.allstarlink.dashboard.module.metric.model.dto;

import lombok.Data;

/**
 * 指标时间范围配置。
 *
 * @author Melody
 */
@Data
public class MetricDateConditionDto {

    private Long fieldId;

    private String fieldName;

    private String fieldNameZh;

    private String dateType;

    private String startTime;

    private String endTime;
}
