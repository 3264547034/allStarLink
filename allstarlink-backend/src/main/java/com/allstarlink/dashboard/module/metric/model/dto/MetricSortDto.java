package com.allstarlink.dashboard.module.metric.model.dto;

import lombok.Data;

/**
 * 指标排序项。
 *
 * @author Melody
 */
@Data
public class MetricSortDto {

    private Long fieldId;

    private String direction;
}
