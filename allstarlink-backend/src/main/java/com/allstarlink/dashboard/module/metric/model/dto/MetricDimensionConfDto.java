package com.allstarlink.dashboard.module.metric.model.dto;

import lombok.Data;

import java.util.List;

/**
 * 指标卡维度配置。
 *
 * @author Melody
 */
@Data
public class MetricDimensionConfDto {

    private List<MetricDimensionItemDto> dimension;
}
