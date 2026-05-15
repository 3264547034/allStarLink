package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.util.ObjectUtil;
import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaSchemaMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaTableMapper;
import com.allstarlink.dashboard.module.meta.enums.MetaStatusEnum;
import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricMapper;
import com.allstarlink.dashboard.module.metric.enums.MeasureTypeEnum;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterItemDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricSaveRequest;
import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 指标定义校验器。
 *
 * @author Melody
 */
@Component
public class MetricDefinitionValidator {

    private final MetaSchemaMapper metaSchemaMapper;

    private final MetaTableMapper metaTableMapper;

    private final MetaFieldMapper metaFieldMapper;

    private final MetricMapper metricMapper;

    private final MetricCycleDetector metricCycleDetector;

    public MetricDefinitionValidator(MetaSchemaMapper metaSchemaMapper,
                                     MetaTableMapper metaTableMapper,
                                     MetaFieldMapper metaFieldMapper,
                                     MetricMapper metricMapper,
                                     MetricJsonCodec metricJsonCodec,
                                     MetricCycleDetector metricCycleDetector) {
        this.metaSchemaMapper = metaSchemaMapper;
        this.metaTableMapper = metaTableMapper;
        this.metaFieldMapper = metaFieldMapper;
        this.metricMapper = metricMapper;
        this.metricCycleDetector = metricCycleDetector;
    }

    public void validateForSave(MetricSaveRequest request, Long currentMetricId) {
        // 1. 先按指标类型路由到对应校验逻辑，收敛不同类型指标的必填项与禁填项约束。
        MetricTypeEnum metricType = MetricTypeEnum.fromCode(request.getType());
        switch (metricType) {
            case SQL_METRICS:
                validateSqlMetric(request);
                break;
            case ATOMIC_METRICS:
                validateAtomicMetric(request);
                break;
            case DERIVED_METRICS:
                validateDerivedMetric(request, currentMetricId);
                break;
            case COMPOSITE_METRICS:
                validateCompositeMetric(request, currentMetricId);
                break;
            default:
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported metric type");
        }

        // 2. 再统一校验字段引用合法性，确保过滤、时间和指标字段都落在有效 schema/table 上。
        if (request.getSchemaId() != null) {
            validateReferencedFields(
                    request.getSchemaId(),
                    CollUtil.emptyIfNull(request.getTableIds()),
                    collectReferencedFieldIds(request.getFieldIds(), request.getFilterConfig(), request.getDateCondition())
            );
        }
    }

    public MetricDO getAvailableMetric(Long metricId) {
        // 1. 先按主键查询指标定义，统一处理不存在或已逻辑删除的场景。
        MetricDO metric = metricMapper.selectById(metricId);
        if (metric == null || (metric.getDelFlag() != null && metric.getDelFlag().intValue() == 1)) {
            throw new BusinessException(MetricErrorCode.METRIC_NOT_FOUND, "metric not found: " + metricId);
        }
        // 2. 查到后直接返回，供派生指标与指标卡等上层校验复用。
        return metric;
    }

    private void validateSqlMetric(MetricSaveRequest request) {
        // 1. 先校验 SQL 指标的数据源与 SQL 本身，保证该类指标具备最小可执行配置。
        assertSchemaExists(request.getSchemaId());
        if (request.getSqlConf() == null || StrUtil.isBlank(request.getSqlConf().getSql())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "sql metric requires sqlConf.sql");
        }
        // 2. 再限制其余业务字段必须为空，维持“原始 SQL 结果直出”的定义边界。
        if (CollUtil.isNotEmpty(request.getTableIds())
                || CollUtil.isNotEmpty(request.getFieldIds())
                || CollUtil.isNotEmpty(request.getParentIds())
                || StrUtil.isNotBlank(request.getMeasureType())
                || ObjectUtil.isNotNull(request.getFilterConfig())
                || ObjectUtil.isNotNull(request.getDateCondition())
                || Boolean.TRUE.equals(request.getHasDateCondition())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "sql metric only supports schemaId and sqlConf");
        }
    }

    private void validateAtomicMetric(MetricSaveRequest request) {
        // 1. 先校验原子指标的数据源、来源表、度量字段和聚合方式，确保配置可直接生成 SQL。
        assertSchemaExists(request.getSchemaId());
        List<Long> tableIds = CollUtil.emptyIfNull(request.getTableIds());
        List<Long> fieldIds = CollUtil.emptyIfNull(request.getFieldIds());
        if (CollUtil.size(tableIds) != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric currently supports exactly one table");
        }
        if (CollUtil.isEmpty(fieldIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric requires fieldIds");
        }
        if (CollUtil.size(fieldIds) != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric currently supports exactly one measure field");
        }
        MeasureTypeEnum.fromCode(request.getMeasureType());
        if (CollUtil.isNotEmpty(request.getParentIds())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric does not support parentIds");
        }
        if (request.getSqlConf() != null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric does not support sqlConf");
        }
        // 2. 再校验字段归属和时间开关配置，避免保存后执行阶段才暴露非法引用。
        validateReferencedFields(request.getSchemaId(), tableIds, fieldIds);
        validateDateConditionSwitch(request.getHasDateCondition(), request.getDateCondition());
    }

    private void validateDerivedMetric(MetricSaveRequest request, Long currentMetricId) {
        // 1. 先按“一个派生指标只对应一个父原子指标”校验基础结构，不再开放多父指标模式。
        assertSchemaExists(request.getSchemaId());
        List<Long> parentIds = CollUtil.emptyIfNull(request.getParentIds());
        if (CollUtil.size(parentIds) != 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric requires exactly one parent metric");
        }
        if (request.getSqlConf() != null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric does not support sqlConf");
        }
        validateDateConditionSwitch(request.getHasDateCondition(), request.getDateCondition());

        // 2. 再校验父指标存在性、schema 一致性和类型合法性，确保派生指标定义符合单父原子指标约束。
        MetricDO parentMetric = getAvailableMetric(parentIds.get(0));
        if (!ObjectUtil.equal(request.getSchemaId(), parentMetric.getSchemaId())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric must share the same schema with parent metric");
        }
        if (MetricTypeEnum.ATOMIC_METRICS != MetricTypeEnum.fromCode(parentMetric.getType())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "derived metric parent must be atomic metric");
        }
        if (Boolean.TRUE.equals(request.getHasDateCondition())
                && parentMetric.getHasDateCondition() != null
                && parentMetric.getHasDateCondition().intValue() == 1) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG,
                    "metric with parent date condition cannot define another date condition");
        }
        metricCycleDetector.checkNoCycle(currentMetricId, parentIds);
    }

    private void validateCompositeMetric(MetricSaveRequest request, Long currentMetricId) {
        // 1. 复合指标仍保留多父指标 + expression 的定义，因此先校验父指标与表达式完整性。
        assertSchemaExists(request.getSchemaId());
        List<Long> parentIds = CollUtil.emptyIfNull(request.getParentIds());
        if (CollUtil.isEmpty(parentIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "composite metric requires parentIds");
        }
        if (StrUtil.isBlank(request.getExpression())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "composite metric requires expression");
        }
        if (request.getSqlConf() != null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "composite metric does not support sqlConf");
        }
        validateDateConditionSwitch(request.getHasDateCondition(), request.getDateCondition());

        // 2. 再校验父指标存在性、同 schema 约束和依赖类型限制，避免组合链路引用非法节点。
        List<MetricDO> parentMetrics = metricMapper.selectByIds(parentIds);
        if (CollUtil.size(parentMetrics) != CollUtil.size(parentIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "parent metrics not found completely");
        }
        for (MetricDO parentMetric : parentMetrics) {
            if (parentMetric.getDelFlag() != null && parentMetric.getDelFlag().intValue() == 1) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "parent metric has been deleted: " + parentMetric.getId());
            }
            if (!ObjectUtil.equal(request.getSchemaId(), parentMetric.getSchemaId())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "parent metrics must share the same schema");
            }
            if (MetricTypeEnum.SQL_METRICS == MetricTypeEnum.fromCode(parentMetric.getType())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "composite metric cannot depend on sql metrics");
            }
        }
        metricCycleDetector.checkNoCycle(currentMetricId, parentIds);
    }

    private void validateReferencedFields(Long schemaId, List<Long> tableIds, List<Long> fieldIds) {
        // 1. 没有字段引用时直接跳过，避免无意义的元数据访问。
        if (CollUtil.isEmpty(fieldIds)) {
            return;
        }

        // 2. 存在字段引用时，批量校验字段是否存在且是否归属于当前指标声明的 schema/table。
        Map<Long, MetaTableDO> tableMap = CollUtil.isEmpty(tableIds)
                ? new LinkedHashMap<Long, MetaTableDO>()
                : toTableMap(metaTableMapper.selectByIds(tableIds));
        List<MetaFieldDO> fields = metaFieldMapper.selectByIds(fieldIds);
        if (CollUtil.size(fields) != CollUtil.size(fieldIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "referenced fields not found completely");
        }
        for (MetaFieldDO field : fields) {
            if (!tableMap.isEmpty() && !tableMap.containsKey(field.getTableId())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "field does not belong to metric tables: " + field.getId());
            }
            MetaTableDO table = tableMap.get(field.getTableId());
            if (table != null && !ObjectUtil.equal(schemaId, table.getSchemaId())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "field does not belong to schema: " + field.getId());
            }
            if (!MetaStatusEnum.isAnalyzable(field.getStatus())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "field is not analyzable: " + field.getId());
            }
            if (table != null && !MetaStatusEnum.isAnalyzable(table.getStatus())) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "table is not analyzable: " + table.getId());
            }
        }
    }

    private void assertSchemaExists(Long schemaId) {
        // 1. 先校验 schemaId 是否传入，避免保存出无来源指标。
        if (schemaId == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "schemaId cannot be null");
        }
        // 2. 再校验元数据源是否存在，保证数据源选择来自有效元数据配置。
        MetaSchemaDO schema = metaSchemaMapper.selectById(schemaId);
        if (schema == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "schema not found: " + schemaId);
        }
    }

    private void validateDateConditionSwitch(Boolean hasDateCondition, MetricDateConditionDto dateCondition) {
        // 1. 开启时间范围开关时必须同时提供时间配置，避免保存出无效开关状态。
        if (Boolean.TRUE.equals(hasDateCondition) && dateCondition == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "dateCondition is required when hasDateCondition is true");
        }
    }

    private List<Long> collectReferencedFieldIds(List<Long> metricFieldIds,
                                                 MetricFilterConfigDto filterConfig,
                                                 MetricDateConditionDto dateCondition) {
        // 1. 先聚合指标字段、过滤字段与时间字段，统一收敛待校验字段集合。
        List<Long> fieldIds = CollUtil.newArrayList(CollUtil.emptyIfNull(metricFieldIds));
        if (filterConfig != null && CollUtil.isNotEmpty(filterConfig.getFilter())) {
            for (MetricFilterItemDto filterNode : filterConfig.getFilter()) {
                if (filterNode != null && filterNode.getFieldId() != null) {
                    fieldIds.add(filterNode.getFieldId());
                }
            }
        }
        if (dateCondition != null && dateCondition.getFieldId() != null) {
            fieldIds.add(dateCondition.getFieldId());
        }
        // 2. 聚合完成后直接返回，供字段归属校验复用。
        return fieldIds;
    }

    private Map<Long, MetaTableDO> toTableMap(List<MetaTableDO> tables) {
        // 1. 先将表列表转换为按主键索引的 Map，便于快速判断字段归属。
        Map<Long, MetaTableDO> tableMap = new LinkedHashMap<Long, MetaTableDO>();
        if (CollUtil.isEmpty(tables)) {
            return tableMap;
        }
        for (MetaTableDO table : tables) {
            tableMap.put(table.getId(), table);
        }
        // 2. 构建完成后返回给字段校验流程复用。
        return tableMap;
    }
}
