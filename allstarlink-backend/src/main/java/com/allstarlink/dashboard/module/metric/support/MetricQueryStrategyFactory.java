package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * 指标查询策略工厂。
 *
 * @author Melody
 */
@Component
public class MetricQueryStrategyFactory {

    private final Map<MetricTypeEnum, MetricQueryStrategy> strategyMap = new EnumMap<MetricTypeEnum, MetricQueryStrategy>(MetricTypeEnum.class);

    public MetricQueryStrategyFactory(List<MetricQueryStrategy> strategies) {
        for (MetricQueryStrategy strategy : strategies) {
            strategyMap.put(strategy.supportType(), strategy);
        }
    }

    public MetricQueryStrategy getStrategy(MetricTypeEnum metricType) {
        // 1. 先按指标类型查找已注册策略，确保不同类型执行逻辑解耦。
        MetricQueryStrategy strategy = strategyMap.get(metricType);
        if (strategy == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported metric query strategy: " + metricType);
        }

        // 2. 找到后直接返回具体策略实例，交由调用方执行。
        return strategy;
    }
}
