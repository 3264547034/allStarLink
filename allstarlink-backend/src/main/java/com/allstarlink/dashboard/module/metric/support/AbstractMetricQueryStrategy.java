package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;

/**
 * 指标查询策略抽象基类。
 *
 * @author Melody
 */
public abstract class AbstractMetricQueryStrategy implements MetricQueryStrategy {

    @Override
    public QueryResult execute(MetricDO metric, MetricResolvedQuery resolvedQuery) {
        // 1. 先统一校验指标状态，避免各具体策略重复处理基础前置逻辑。
        assertMetricAvailable(metric);

        // 2. 再交由具体策略完成自身执行逻辑。
        return doExecute(metric, resolvedQuery);
    }

    protected abstract QueryResult doExecute(MetricDO metric, MetricResolvedQuery resolvedQuery);

    protected void assertMetricAvailable(MetricDO metric) {
        // 1. 先校验指标是否存在，避免空对象参与后续查询流程。
        if (metric == null) {
            throw new BusinessException(MetricErrorCode.METRIC_NOT_FOUND, "metric not found");
        }

        // 2. 再统一校验启用状态和删除标记，保证执行入口行为一致。
        if (metric.getDelFlag() != null && metric.getDelFlag().intValue() == 1) {
            throw new BusinessException(MetricErrorCode.METRIC_NOT_FOUND, "metric has been deleted: " + metric.getId());
        }
        if (metric.getStatus() == null || metric.getStatus().intValue() != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric is disabled: " + metric.getId());
        }
    }
}
