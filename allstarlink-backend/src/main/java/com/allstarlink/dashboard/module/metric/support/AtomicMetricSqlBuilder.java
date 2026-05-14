package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.metric.enums.DateTypeEnum;
import com.allstarlink.dashboard.module.metric.enums.FilterOperatorEnum;
import com.allstarlink.dashboard.module.metric.enums.MeasureTypeEnum;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterItemDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSortDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 原子指标 SQL 构造器。
 *
 * @author Melody
 */
@Component
public class AtomicMetricSqlBuilder {

    private final MetricJsonCodec metricJsonCodec;

    public AtomicMetricSqlBuilder(MetricJsonCodec metricJsonCodec) {
        this.metricJsonCodec = metricJsonCodec;
    }

    public MetricSqlBuildResult build(MetricDO metric,
                                      MetricResolvedQuery resolvedQuery,
                                      MetaTableDO table,
                                      Map<Long, MetaFieldDO> fieldMap) {
        // 1. 先根据维度、度量和过滤条件逐段拼接 SQL，保持生成过程清晰可控。
        List<Long> measureFieldIds = metricJsonCodec.readLongList(metric.getFieldIds());
        if (CollUtil.isEmpty(measureFieldIds)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "atomic metric fieldIds cannot be empty");
        }
        MetaFieldDO measureField = fieldMap.get(measureFieldIds.get(0));
        if (measureField == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric measure field not found");
        }
        String tableName = quoteIdentifier(table.getName());
        StringBuilder sqlBuilder = new StringBuilder("SELECT ");
        appendSelectDimensions(sqlBuilder, resolvedQuery.getDimensionFieldIds(), fieldMap);
        appendMetricExpression(sqlBuilder, MeasureTypeEnum.fromCode(metric.getMeasureType()), measureField);
        sqlBuilder.append(" FROM ").append(tableName).append(" WHERE 1 = 1");

        // 2. 再按统一规则追加过滤和时间条件，并输出最终 SQL 与命名参数。
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        appendFilterConditions(sqlBuilder, params, resolvedQuery.getFilterConfig(), fieldMap);
        appendDateCondition(sqlBuilder, params, resolvedQuery.getDateCondition(), fieldMap);
        appendGroupBy(sqlBuilder, resolvedQuery.getDimensionFieldIds(), fieldMap);
        appendOrderBy(sqlBuilder, resolvedQuery.getSorts(), fieldMap);
        appendLimit(sqlBuilder, params, resolvedQuery.getLimit());

        MetricSqlBuildResult result = new MetricSqlBuildResult();
        result.setSql(sqlBuilder.toString());
        result.setParams(params);
        return result;
    }

    private void appendSelectDimensions(StringBuilder sqlBuilder, List<Long> dimensionFieldIds, Map<Long, MetaFieldDO> fieldMap) {
        // 1. 无维度场景直接跳过，查询将返回单值指标结果。
        if (CollUtil.isEmpty(dimensionFieldIds)) {
            return;
        }

        // 2. 有维度场景先按顺序写入 SELECT 列，再为后续 GROUP BY 保持同样顺序。
        for (Long dimensionFieldId : dimensionFieldIds) {
            MetaFieldDO field = fieldMap.get(dimensionFieldId);
            if (field == null) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "dimension field not found: " + dimensionFieldId);
            }
            sqlBuilder.append(quoteIdentifier(field.getName())).append(" AS ").append(quoteIdentifier(field.getName())).append(", ");
        }
    }

    private void appendMetricExpression(StringBuilder sqlBuilder, MeasureTypeEnum measureType, MetaFieldDO measureField) {
        // 1. 先根据聚合方式生成指标主表达式，统一输出 metric_value 别名。
        String columnName = quoteIdentifier(measureField.getName());
        switch (measureType) {
            case SUM:
                sqlBuilder.append("SUM(").append(columnName).append(")");
                break;
            case AVG:
                sqlBuilder.append("AVG(").append(columnName).append(")");
                break;
            case COUNT:
                sqlBuilder.append("COUNT(").append(columnName).append(")");
                break;
            case DISTINCT_COUNT:
                sqlBuilder.append("COUNT(DISTINCT ").append(columnName).append(")");
                break;
            case MAX:
                sqlBuilder.append("MAX(").append(columnName).append(")");
                break;
            case MIN:
                sqlBuilder.append("MIN(").append(columnName).append(")");
                break;
            default:
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported measure type");
        }

        // 2. 再统一补充结果别名，便于派生指标和前端结果消费复用。
        sqlBuilder.append(" AS metric_value");
    }

    private void appendFilterConditions(StringBuilder sqlBuilder,
                                        Map<String, Object> params,
                                        MetricFilterConfigDto filterConfig,
                                        Map<Long, MetaFieldDO> fieldMap) {
        // 1. 未配置过滤项直接跳过，保持生成 SQL 最小化。
        if (filterConfig == null || CollUtil.isEmpty(filterConfig.getFilter())) {
            return;
        }

        // 2. 按统一操作符映射构造 where 片段，并同步写入命名参数。
        List<MetricFilterItemDto> filterItems = filterConfig.getFilter();
        for (int i = 0; i < filterItems.size(); i++) {
            MetricFilterItemDto item = filterItems.get(i);
            Long fieldId = item == null ? null : item.getFieldId();
            MetaFieldDO field = fieldMap.get(fieldId);
            if (field == null) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "filter field not found: " + fieldId);
            }
            String columnName = quoteIdentifier(field.getName());
            String paramName = "filterParam" + i;
            FilterOperatorEnum operatorEnum = FilterOperatorEnum.fromCode(item.getOpt());
            switch (operatorEnum) {
                case EQ:
                    sqlBuilder.append(" AND ").append(columnName).append(" = :").append(paramName);
                    params.put(paramName, extractSingleFilterValue(item));
                    break;
                case NE:
                    sqlBuilder.append(" AND ").append(columnName).append(" != :").append(paramName);
                    params.put(paramName, extractSingleFilterValue(item));
                    break;
                case GT:
                    sqlBuilder.append(" AND ").append(columnName).append(" > :").append(paramName);
                    params.put(paramName, extractSingleFilterValue(item));
                    break;
                case LT:
                    sqlBuilder.append(" AND ").append(columnName).append(" < :").append(paramName);
                    params.put(paramName, extractSingleFilterValue(item));
                    break;
                case GE:
                    sqlBuilder.append(" AND ").append(columnName).append(" >= :").append(paramName);
                    params.put(paramName, extractSingleFilterValue(item));
                    break;
                case LE:
                    sqlBuilder.append(" AND ").append(columnName).append(" <= :").append(paramName);
                    params.put(paramName, extractSingleFilterValue(item));
                    break;
                case BETWEEN:
                    sqlBuilder.append(" AND ").append(columnName)
                            .append(" BETWEEN :").append(paramName).append("Start")
                            .append(" AND :").append(paramName).append("End");
                    List<Object> betweenValues = extractBetweenFilterValue(item);
                    params.put(paramName + "Start", betweenValues.get(0));
                    params.put(paramName + "End", betweenValues.get(1));
                    break;
                case IN:
                    sqlBuilder.append(" AND ").append(columnName).append(" IN (:").append(paramName).append(")");
                    params.put(paramName, extractListFilterValue(item));
                    break;
                case NOT_IN:
                    sqlBuilder.append(" AND ").append(columnName).append(" NOT IN (:").append(paramName).append(")");
                    params.put(paramName, extractListFilterValue(item));
                    break;
                case LIKE:
                    sqlBuilder.append(" AND ").append(columnName).append(" LIKE :").append(paramName);
                    params.put(paramName, "%" + String.valueOf(extractSingleFilterValue(item)) + "%");
                    break;
                case IS_NULL:
                    sqlBuilder.append(" AND ").append(columnName).append(" IS NULL");
                    break;
                case IS_NOT_NULL:
                    sqlBuilder.append(" AND ").append(columnName).append(" IS NOT NULL");
                    break;
                default:
                    throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported filter operator");
            }
        }
    }

    private void appendDateCondition(StringBuilder sqlBuilder,
                                     Map<String, Object> params,
                                     MetricDateConditionDto dateCondition,
                                     Map<Long, MetaFieldDO> fieldMap) {
        /* 1. 未启用时间条件时直接跳过，避免额外 where 子句。 */
        if (dateCondition == null) {
            return;
        }
        Long fieldId = dateCondition.getFieldId();
        MetaFieldDO field = fieldMap.get(fieldId);
        if (field == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "date field not found: " + fieldId);
        }
        String columnName = quoteIdentifier(field.getName());
        DateTypeEnum dateTypeEnum = DateTypeEnum.fromCode(dateCondition.getDateType());

        /* 2. 判断时间字段是否为数值型（如 ClickHouse 的 Int64 时间戳）。 */
        boolean isNumericField = isNumericColumnType(field);

        /* 3. 按日期类型计算边界，并统一追加到 where 子句和命名参数中。 */
        if (DateTypeEnum.CUSTOM == dateTypeEnum) {
            String startTime = dateCondition.getStartTime();
            String endTime = dateCondition.getEndTime();
            if (StrUtil.isBlank(startTime) || StrUtil.isBlank(endTime)) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "custom date condition requires startTime and endTime");
            }
            if (isNumericField) {
                /* 3a. 数值型字段：将 YYYY-MM-DD 转为 YYYYMMDD00 / YYYYMMDD23。 */
                sqlBuilder.append(" AND ").append(columnName).append(" >= :dateStart AND ").append(columnName).append(" <= :dateEnd");
                params.put("dateStart", Long.parseLong(startTime.replace("-", "") + "00"));
                params.put("dateEnd", Long.parseLong(endTime.replace("-", "") + "23"));
            } else {
                sqlBuilder.append(" AND ").append(columnName).append(" >= :dateStart AND ").append(columnName).append(" <= :dateEnd");
                params.put("dateStart", startTime);
                params.put("dateEnd", endTime);
            }
            return;
        }

        /* 4. 快捷类型统一计算边界。 */
        if (isNumericField) {
            Long[] range = resolveNumericDateRange(dateTypeEnum);
            sqlBuilder.append(" AND ").append(columnName).append(" >= :dateStart AND ").append(columnName).append(" < :dateEnd");
            params.put("dateStart", range[0]);
            params.put("dateEnd", range[1]);
        } else {
            LocalDateTime[] range = resolveDateRange(dateTypeEnum);
            sqlBuilder.append(" AND ").append(columnName).append(" >= :dateStart AND ").append(columnName).append(" < :dateEnd");
            params.put("dateStart", range[0]);
            params.put("dateEnd", range[1]);
        }
    }

    private void appendGroupBy(StringBuilder sqlBuilder, List<Long> dimensionFieldIds, Map<Long, MetaFieldDO> fieldMap) {
        // 1. 无维度场景无需分组，直接返回单行聚合结果。
        if (CollUtil.isEmpty(dimensionFieldIds)) {
            return;
        }

        // 2. 有维度场景按 SELECT 中相同字段顺序补充 GROUP BY。
        sqlBuilder.append(" GROUP BY ");
        for (int i = 0; i < dimensionFieldIds.size(); i++) {
            MetaFieldDO field = fieldMap.get(dimensionFieldIds.get(i));
            if (field == null) {
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "group field not found");
            }
            if (i > 0) {
                sqlBuilder.append(", ");
            }
            sqlBuilder.append(quoteIdentifier(field.getName()));
        }
    }

    private void appendOrderBy(StringBuilder sqlBuilder, List<MetricSortDto> sorts, Map<Long, MetaFieldDO> fieldMap) {
        // 1. 未配置排序项直接跳过，保持 SQL 简洁。
        if (CollUtil.isEmpty(sorts)) {
            return;
        }

        // 2. 有排序场景按 fieldId 映射为列名，并补充排序方向。
        sqlBuilder.append(" ORDER BY ");
        for (int i = 0; i < sorts.size(); i++) {
            if (i > 0) {
                sqlBuilder.append(", ");
            }
            MetricSortDto sort = sorts.get(i);
            if (sort == null) {
                continue;
            }
            Long fieldId = sort.getFieldId();
            if (fieldId != null && fieldMap.containsKey(fieldId)) {
                sqlBuilder.append(quoteIdentifier(fieldMap.get(fieldId).getName()));
            } else {
                sqlBuilder.append("metric_value");
            }
            if ("DESC".equalsIgnoreCase(sort.getDirection())) {
                sqlBuilder.append(" DESC");
            } else {
                sqlBuilder.append(" ASC");
            }
        }
    }

    private void appendLimit(StringBuilder sqlBuilder, Map<String, Object> params, Integer limit) {
        // 1. 未设置行数限制或不合法数值时直接跳过。
        if (limit == null || limit <= 0) {
            return;
        }

        // 2. 使用命名参数绑定 LIMIT 值，避免 SQL 注入风险。
        sqlBuilder.append(" LIMIT :queryLimit");
        params.put("queryLimit", limit);
    }

    private LocalDateTime[] resolveDateRange(DateTypeEnum dateTypeEnum) {
        // 1. 先基于当前日期计算不同快捷时间类型的起止边界。
        LocalDate today = LocalDate.now();
        switch (dateTypeEnum) {
            case TODAY:
                return new LocalDateTime[]{today.atStartOfDay(), today.plusDays(1).atStartOfDay()};
            case LAST_7DAYS:
                return new LocalDateTime[]{today.minusDays(6).atStartOfDay(), today.plusDays(1).atStartOfDay()};
            case LAST_MONTH:
                LocalDate firstDayOfLastMonth = today.minusMonths(1).withDayOfMonth(1);
                return new LocalDateTime[]{firstDayOfLastMonth.atStartOfDay(), firstDayOfLastMonth.plusMonths(1).atStartOfDay()};
            case LAST_YEAR:
                LocalDate firstDayOfLastYear = today.minusYears(1).withDayOfYear(1);
                return new LocalDateTime[]{firstDayOfLastYear.atStartOfDay(), firstDayOfLastYear.plusYears(1).atStartOfDay()};
            default:
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported date type");
        }
    }

    /**
     * 将 LocalDate 转为数值型时间戳 YYYYMMDD00。
     *
     * @param date 日期
     * @return 数值型时间戳，如 2026050500
     */
    private Long toNumericDate(LocalDate date) {
        return Long.parseLong(date.format(DateTimeFormatter.ofPattern("yyyyMMdd")) + "00");
    }

    /**
     * 解析数值型时间字段的快捷日期范围。
     *
     * @param dateTypeEnum 日期类型枚举
     * @return [start, end) 数值型时间范围
     */
    private Long[] resolveNumericDateRange(DateTypeEnum dateTypeEnum) {
        // 1. 基于当前日期计算快捷时间类型的数值起止边界。
        LocalDate today = LocalDate.now();
        switch (dateTypeEnum) {
            case TODAY:
                return new Long[]{toNumericDate(today), toNumericDate(today.plusDays(1))};
            case LAST_7DAYS:
                return new Long[]{toNumericDate(today.minusDays(6)), toNumericDate(today.plusDays(1))};
            case LAST_MONTH:
                LocalDate firstDayOfLastMonth = today.minusMonths(1).withDayOfMonth(1);
                return new Long[]{toNumericDate(firstDayOfLastMonth), toNumericDate(firstDayOfLastMonth.plusMonths(1))};
            case LAST_YEAR:
                LocalDate firstDayOfLastYear = today.minusYears(1).withDayOfYear(1);
                return new Long[]{toNumericDate(firstDayOfLastYear), toNumericDate(firstDayOfLastYear.plusYears(1))};
            default:
                throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported date type");
        }
    }

    private Object extractSingleFilterValue(MetricFilterItemDto item) {
        // 1. 兼容 value 为数组或单值两种写法，统一读取单值表达。
        List<Object> values = item == null ? null : item.getValue();
        if (CollUtil.isEmpty(values)) {
            return null;
        }

        // 2. 返回数组首值，兼容前端统一用数组传单值过滤的约定。
        return values.get(0);
    }

    private Object extractListFilterValue(MetricFilterItemDto item) {
        // 1. IN/NOT_IN 要求 value 为数组，统一转成 Java List 交给 JDBC 处理。
        if (item == null || CollUtil.isEmpty(item.getValue())) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "filter value must be array for IN/NOT_IN");
        }

        // 2. 直接使用 DTO 中的值列表，保留字符串、数字和布尔值的原始类型。
        return item.getValue();
    }

    private List<Object> extractBetweenFilterValue(MetricFilterItemDto item) {
        // 1. BETWEEN 要求 value 中包含两个值，分别表示区间起点和终点。
        if (item == null || CollUtil.isEmpty(item.getValue()) || item.getValue().size() != 2) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "filter value must contain exactly 2 items for BETWEEN");
        }

        // 2. 直接返回原始值列表，保持值类型交给 JDBC 参数绑定处理。
        return item.getValue();
    }

    private String quoteIdentifier(String identifier) {
        return "`" + identifier + "`";
    }

    /**
     * 判断字段是否为数值数据库类型（如 Int64、UInt32、BIGINT）。
     */
    private boolean isNumericColumnType(MetaFieldDO field) {
        /* 1. 空字段或空类型直接判否，避免空指针。 */
        if (field == null || field.getDataType() == null) {
            return false;
        }
        /* 2. 按原始数据库类型名中的关键字判断，兼容 MySQL / ClickHouse 常见数值类型。 */
        String type = field.getDataType().toUpperCase();
        return type.contains("INT") || type.contains("FLOAT")
                || type.contains("DOUBLE") || type.contains("DECIMAL");
    }
}
