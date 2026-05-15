package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricMapper;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.context.annotation.Lazy;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * 派生指标查询策略。
 *
 * @author Melody
 */
@Component
public class DerivedMetricQueryStrategy extends AbstractMetricQueryStrategy {

    private final MetricMapper metricMapper;

    private final MetricJsonCodec metricJsonCodec;

    private final MetricConditionResolver metricConditionResolver;

    private final ObjectProvider<MetricQueryStrategyFactory> strategyFactoryProvider;

    public DerivedMetricQueryStrategy(MetricMapper metricMapper,
                                      MetricJsonCodec metricJsonCodec,
                                      MetricConditionResolver metricConditionResolver,
                                      @Lazy ObjectProvider<MetricQueryStrategyFactory> strategyFactoryProvider) {
        this.metricMapper = metricMapper;
        this.metricJsonCodec = metricJsonCodec;
        this.metricConditionResolver = metricConditionResolver;
        this.strategyFactoryProvider = strategyFactoryProvider;
    }

    @Override
    public MetricTypeEnum supportType() {
        return MetricTypeEnum.DERIVED_METRICS;
    }

    @Override
    protected QueryResult doExecute(MetricDO metric, MetricResolvedQuery resolvedQuery) {
        // 1. 先校验派生指标父指标配置，当前派生指标执行链路只支持单父原子指标。
        List<Long> parentIds = metricJsonCodec.readLongList(metric.getParentIds());
        if (CollUtil.size(parentIds) != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric requires exactly one parent metric");
        }

        // 2. 再加载并校验父指标定义，确保执行阶段不会落到非法父指标类型上。
        MetricDO parentMetric = metricMapper.selectById(parentIds.get(0));
        if (parentMetric == null || (parentMetric.getDelFlag() != null && parentMetric.getDelFlag().intValue() == 1)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric parent not found: " + parentIds.get(0));
        }
        if (MetricTypeEnum.ATOMIC_METRICS != MetricTypeEnum.fromCode(parentMetric.getType())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric parent must be atomic metric");
        }

        // 3. 最后继承外层查询条件并委托原子指标策略执行，复用原子指标的 SQL 生成与查询能力。
        MetricResolvedQuery parentQuery = metricConditionResolver.resolveForNestedMetric(parentMetric, resolvedQuery);
        return strategyFactoryProvider.getObject()
                .getStrategy(MetricTypeEnum.ATOMIC_METRICS)
                .execute(parentMetric, parentQuery);
    }
}
