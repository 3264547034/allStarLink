package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.map.MapUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.service.JdbcQueryService;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaTableMapper;
import com.allstarlink.dashboard.module.meta.enums.MetaStatusEnum;
import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterItemDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSortDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 原子指标查询策略。
 *
 * @author Melody
 */
@Component
public class AtomicMetricQueryStrategy extends AbstractMetricQueryStrategy {

    private final JdbcQueryService jdbcQueryService;

    private final MetaTableMapper metaTableMapper;

    private final MetaFieldMapper metaFieldMapper;

    private final MetricJsonCodec metricJsonCodec;

    private final AtomicMetricSqlBuilder atomicMetricSqlBuilder;

    public AtomicMetricQueryStrategy(JdbcQueryService jdbcQueryService,
                                     MetaTableMapper metaTableMapper,
                                     MetaFieldMapper metaFieldMapper,
                                     MetricJsonCodec metricJsonCodec,
                                     AtomicMetricSqlBuilder atomicMetricSqlBuilder) {
        this.jdbcQueryService = jdbcQueryService;
        this.metaTableMapper = metaTableMapper;
        this.metaFieldMapper = metaFieldMapper;
        this.metricJsonCodec = metricJsonCodec;
        this.atomicMetricSqlBuilder = atomicMetricSqlBuilder;
    }

    @Override
    public MetricTypeEnum supportType() {
        return MetricTypeEnum.ATOMIC_METRICS;
    }

    @Override
    protected QueryResult doExecute(MetricDO metric, MetricResolvedQuery resolvedQuery) {
        // 1. 先加载原子指标依赖的表和字段元数据，构造 SQL 所需上下文。
        List<Long> tableIds = metricJsonCodec.readLongList(metric.getTableIds());
        if (CollUtil.size(tableIds) != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric currently supports exactly one table");
        }
        List<MetaTableDO> tables = metaTableMapper.selectByIds(tableIds);
        if (CollUtil.size(tables) != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric table not found");
        }
        if (!MetaStatusEnum.isAnalyzable(tables.get(0).getStatus())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric table is not analyzable");
        }
        Map<Long, MetaFieldDO> fieldMap = loadFieldMap(metric, resolvedQuery);

        // 2. 再生成原子指标 SQL 并委派给统一 JDBC 查询服务执行。
        MetricSqlBuildResult sqlBuildResult = atomicMetricSqlBuilder.build(metric, resolvedQuery, tables.get(0), fieldMap);
        return jdbcQueryService.execute(metric.getSchemaId(), sqlBuildResult.getSql(), sqlBuildResult.getParams());
    }

    private Map<Long, MetaFieldDO> loadFieldMap(MetricDO metric, MetricResolvedQuery resolvedQuery) {
        // 1. 先汇总度量、维度、过滤、排序和时间条件涉及的全部字段 ID。
        List<Long> fieldIds = CollUtil.newArrayList(metricJsonCodec.readLongList(metric.getFieldIds()));
        fieldIds.addAll(resolvedQuery.getDimensionFieldIds());
        collectFilterFields(fieldIds, resolvedQuery.getFilterConfig());
        collectSortFields(fieldIds, resolvedQuery.getSorts());
        collectDateField(fieldIds, resolvedQuery.getDateCondition());
        if (CollUtil.isEmpty(fieldIds)) {
            return MapUtil.empty();
        }

        // 2. 再按字段 ID 批量加载元数据，组装为 Map 便于 SQL 构造复用。
        List<MetaFieldDO> fields = metaFieldMapper.selectByIds(fieldIds);
        Map<Long, MetaFieldDO> fieldMap = new LinkedHashMap<Long, MetaFieldDO>();
        for (MetaFieldDO field : fields) {
            if (!MetaStatusEnum.isAnalyzable(field.getStatus())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric field is not analyzable: " + field.getId());
            }
            fieldMap.put(field.getId(), field);
        }
        return fieldMap;
    }

    private void collectFilterFields(List<Long> fieldIds, MetricFilterConfigDto filterConfig) {
        // 1. 未配置过滤条件时直接跳过，避免无效遍历。
        if (filterConfig == null || CollUtil.isEmpty(filterConfig.getFilter())) {
            return;
        }

        // 2. 逐个提取过滤项中的 fieldId，供统一元数据批量查询使用。
        for (MetricFilterItemDto filterNode : filterConfig.getFilter()) {
            if (filterNode != null && filterNode.getFieldId() != null) {
                fieldIds.add(filterNode.getFieldId());
            }
        }
    }

    private void collectSortFields(List<Long> fieldIds, List<MetricSortDto> sorts) {
        // 1. 未配置排序项时直接跳过。
        if (CollUtil.isEmpty(sorts)) {
            return;
        }

        // 2. 提取排序字段 ID，保证 ORDER BY 构造能拿到字段名。
        for (MetricSortDto sort : sorts) {
            if (sort != null && sort.getFieldId() != null) {
                fieldIds.add(sort.getFieldId());
            }
        }
    }

    private void collectDateField(List<Long> fieldIds, MetricDateConditionDto dateCondition) {
        // 1. 未配置时间条件时直接跳过。
        if (dateCondition == null || dateCondition.getFieldId() == null) {
            return;
        }

        // 2. 提取时间字段 ID，保证后续时间条件构造能拿到字段名。
        fieldIds.add(dateCondition.getFieldId());
    }
}
