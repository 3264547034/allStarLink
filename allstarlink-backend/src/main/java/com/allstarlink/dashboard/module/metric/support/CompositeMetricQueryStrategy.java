package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import org.springframework.stereotype.Component;

/**
 * 复合指标查询策略。
 *
 * @author Melody
 */
@Component
public class CompositeMetricQueryStrategy extends AbstractMetricQueryStrategy {

    @Override
    public MetricTypeEnum supportType() {
        return MetricTypeEnum.COMPOSITE_METRICS;
    }

    @Override
    protected QueryResult doExecute(MetricDO metric, MetricResolvedQuery resolvedQuery) {
        // 1. 当前阶段先保留复合指标策略入口，方便未来扩展而不调整整体路由结构。
        // 2. 实际执行直接返回受控异常，明确当前版本尚未开放该能力。
        throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "composite metrics are not implemented yet");
    }
}
