package com.allstarlink.dashboard.module.meta.support;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.module.metric.enums.MetricDataTypeEnum;
import org.springframework.stereotype.Component;

/**
 * 元字段类型到指标配置数据类型的转换器。
 *
 * @author Codex
 */
@Component
public class MetaFieldDataTypeResolver {

    /**
     * 将数据库原生字段类型映射为指标配置可识别的数据类型。
     *
     * @param rawDataType 元字段原始类型
     * @return 指标数据类型
     */
    public MetricDataTypeEnum resolve(String rawDataType) {
        // 1. 空类型兜底为字符串，避免前端构造配置时出现空值分支。
        if (StrUtil.isBlank(rawDataType)) {
            return MetricDataTypeEnum.STRING;
        }

        // 2. 按常见 MySQL 原生类型归并为指标层统一数据类型。
        String normalizedType = rawDataType.trim().toUpperCase();
        if (isStringType(normalizedType)) {
            return MetricDataTypeEnum.STRING;
        }
        if (isNumberType(normalizedType)) {
            return MetricDataTypeEnum.NUMBER;
        }
        if (isDateTimeType(normalizedType)) {
            return MetricDataTypeEnum.DATETIME;
        }
        if (isBooleanType(normalizedType)) {
            return MetricDataTypeEnum.BOOLEAN;
        }

        // 3. 未识别类型统一降级为字符串，保证配置侧兼容性优先。
        return MetricDataTypeEnum.STRING;
    }

    private boolean isStringType(String normalizedType) {
        return "CHAR".equals(normalizedType)
                || "VARCHAR".equals(normalizedType)
                || "TEXT".equals(normalizedType)
                || "TINYTEXT".equals(normalizedType)
                || "MEDIUMTEXT".equals(normalizedType)
                || "LONGTEXT".equals(normalizedType)
                || "ENUM".equals(normalizedType)
                || "SET".equals(normalizedType)
                || "JSON".equals(normalizedType);
    }

    private boolean isNumberType(String normalizedType) {
        return "INT".equals(normalizedType)
                || "INTEGER".equals(normalizedType)
                || "BIGINT".equals(normalizedType)
                || "SMALLINT".equals(normalizedType)
                || "MEDIUMINT".equals(normalizedType)
                || "TINYINT".equals(normalizedType)
                || "DECIMAL".equals(normalizedType)
                || "NUMERIC".equals(normalizedType)
                || "FLOAT".equals(normalizedType)
                || "DOUBLE".equals(normalizedType)
                || "REAL".equals(normalizedType);
    }

    private boolean isDateTimeType(String normalizedType) {
        return "DATE".equals(normalizedType)
                || "DATETIME".equals(normalizedType)
                || "TIMESTAMP".equals(normalizedType)
                || "TIME".equals(normalizedType)
                || "YEAR".equals(normalizedType);
    }

    private boolean isBooleanType(String normalizedType) {
        return "BOOLEAN".equals(normalizedType)
                || "BOOL".equals(normalizedType)
                || "BIT".equals(normalizedType);
    }
}
