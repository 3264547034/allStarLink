package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;

/**
 * 指标查询策略。
 *
 * @author Melody
 */
public interface MetricQueryStrategy {

    MetricTypeEnum supportType();

    QueryResult execute(MetricDO metric, MetricResolvedQuery resolvedQuery);
}
