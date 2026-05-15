package com.allstarlink.dashboard.module.metric.model.dto;

import lombok.Data;

/**
 * 自定义 SQL 指标配置。
 *
 * @author Melody
 */
@Data
public class MetricSqlConfDto {

    private String sql;

    private MetricSqlQueryConfDto conf;
}
