package com.allstarlink.dashboard.module.metric.model.dto;

import lombok.Data;

import java.util.List;

/**
 * 指标过滤配置。
 *
 * @author Melody
 */
@Data
public class MetricFilterConfigDto {

    private List<MetricFilterItemDto> filter;
}
