package com.allstarlink.dashboard.module.metric.service;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardExecuteRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricExecuteRequest;

/**
 * 指标查询服务。
 *
 * @author Melody
 */
public interface MetricQueryService {

    QueryResult executeMetric(MetricExecuteRequest request);

    QueryResult executeMetricCard(MetricCardExecuteRequest request);
}
