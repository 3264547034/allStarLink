package com.allstarlink.dashboard.module.metric.service.impl;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricCardMapper;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricMapper;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.entity.MetricCardDO;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardExecuteRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricExecuteRequest;
import com.allstarlink.dashboard.module.metric.service.MetricQueryService;
import com.allstarlink.dashboard.module.metric.support.MetricConditionResolver;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;
import com.allstarlink.dashboard.module.metric.support.MetricQueryStrategyFactory;
import com.allstarlink.dashboard.module.metric.support.MetricResolvedQuery;
import org.springframework.stereotype.Service;

/**
 * 指标查询服务实现。
 *
 * @author Melody
 */
@Service
public class MetricQueryServiceImpl implements MetricQueryService {

    private final MetricMapper metricMapper;

    private final MetricCardMapper metricCardMapper;

    private final MetricConditionResolver metricConditionResolver;

    private final MetricQueryStrategyFactory metricQueryStrategyFactory;

    public MetricQueryServiceImpl(MetricMapper metricMapper,
                                  MetricCardMapper metricCardMapper,
                                  MetricConditionResolver metricConditionResolver,
                                  MetricQueryStrategyFactory metricQueryStrategyFactory) {
        this.metricMapper = metricMapper;
        this.metricCardMapper = metricCardMapper;
        this.metricConditionResolver = metricConditionResolver;
        this.metricQueryStrategyFactory = metricQueryStrategyFactory;
    }

    @Override
    public QueryResult executeMetric(MetricExecuteRequest request) {
        // 1. 先加载指标定义并归并运行时条件，形成统一执行上下文。
        MetricDO metric = getAvailableMetric(request.getMetricId());
        MetricResolvedQuery resolvedQuery = metricConditionResolver.resolveForMetric(metric, request);

        // 2. 再按指标类型路由到对应策略执行具体查询逻辑。
        return metricQueryStrategyFactory.getStrategy(MetricTypeEnum.fromCode(metric.getType())).execute(metric, resolvedQuery);
    }

    @Override
    public QueryResult executeMetricCard(MetricCardExecuteRequest request) {
        // 1. 先加载指标卡及其绑定指标，并统一归并卡片和运行时条件。
        MetricCardDO metricCard = metricCardMapper.selectById(request.getMetricCardId());
        if (metricCard == null || (metricCard.getDelFlag() != null && metricCard.getDelFlag().intValue() == 1)) {
            throw new BusinessException(MetricErrorCode.METRIC_CARD_NOT_FOUND, "metric card not found: " + request.getMetricCardId());
        }
        MetricDO metric = getAvailableMetric(metricCard.getMetricId());
        MetricResolvedQuery resolvedQuery = metricConditionResolver.resolveForCard(metric, metricCard, request);

        // 2. 再按指标类型路由到具体策略，输出最终查询结果。
        return metricQueryStrategyFactory.getStrategy(MetricTypeEnum.fromCode(metric.getType())).execute(metric, resolvedQuery);
    }

    private MetricDO getAvailableMetric(Long metricId) {
        // 1. 先查询指标定义，统一处理不存在和已删除场景。
        MetricDO metric = metricMapper.selectById(metricId);
        if (metric == null || (metric.getDelFlag() != null && metric.getDelFlag().intValue() == 1)) {
            throw new BusinessException(MetricErrorCode.METRIC_NOT_FOUND, "metric not found: " + metricId);
        }

        // 2. 查询成功后直接返回给调用方复用。
        return metric;
    }
}
