package com.allstarlink.dashboard.module.metric.support;

import lombok.Data;

import java.util.Map;

/**
 * 原子指标 SQL 构造结果。
 *
 * @author Melody
 */
@Data
public class MetricSqlBuildResult {

    private String sql;
    private Map<String, Object> params;
}
