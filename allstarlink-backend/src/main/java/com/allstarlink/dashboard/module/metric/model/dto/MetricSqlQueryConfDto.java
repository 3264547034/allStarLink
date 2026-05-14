package com.allstarlink.dashboard.module.metric.model.dto;

import lombok.Data;

import java.util.List;

/**
 * 自定义 SQL 指标结果配置。
 *
 * @author Melody
 */
@Data
public class MetricSqlQueryConfDto {

    private String metric;

    private List<String> dimensions;

    private String timeField;
}
