package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricMapper;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import org.springframework.stereotype.Component;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * 指标依赖环检测器。
 *
 * @author Melody
 */
@Component
public class MetricCycleDetector {

    private final MetricMapper metricMapper;

    private final MetricJsonCodec metricJsonCodec;

    public MetricCycleDetector(MetricMapper metricMapper, MetricJsonCodec metricJsonCodec) {
        this.metricMapper = metricMapper;
        this.metricJsonCodec = metricJsonCodec;
    }

    public void checkNoCycle(Long currentMetricId, List<Long> parentIds) {
        // 1. 新建阶段或无父指标阶段直接跳过，避免无意义递归。
        if (currentMetricId == null || CollUtil.isEmpty(parentIds)) {
            return;
        }

        // 2. 更新阶段从当前指标向上做 DFS，一旦回到自身即判定存在循环依赖。
        for (Long parentId : parentIds) {
            if (containsMetric(parentId, currentMetricId, new HashSet<Long>())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                        "metric dependency cycle detected: " + currentMetricId);
            }
        }
    }

    private boolean containsMetric(Long metricId, Long targetMetricId, Set<Long> visited) {
        // 1. 已访问节点直接剪枝，避免重复遍历和死循环。
        if (metricId == null || !visited.add(metricId)) {
            return false;
        }
        if (metricId.equals(targetMetricId)) {
            return true;
        }

        // 2. 再递归检查父指标链路，任一分支命中目标即视为成环。
        MetricDO metric = metricMapper.selectById(metricId);
        if (metric == null) {
            return false;
        }
        List<Long> parentIds = metricJsonCodec.readLongList(metric.getParentIds());
        for (Long parentId : parentIds) {
            if (containsMetric(parentId, targetMetricId, visited)) {
                return true;
            }
        }
        return false;
    }
}
