package com.allstarlink.dashboard.module.metric.enums;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;

/**
 * 指标类型枚举。
 *
 * @author Melody
 */
public enum MetricTypeEnum {

    ATOMIC_METRICS,
    DERIVED_METRICS,
    COMPOSITE_METRICS,
    SQL_METRICS;

    public static MetricTypeEnum fromCode(String code) {
        // 1. 先校验类型编码是否为空，避免后续 valueOf 抛出不明确异常。
        if (StrUtil.isBlank(code)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric type cannot be blank");
        }

        // 2. 再统一转换为枚举，非法类型收敛为受控业务异常。
        try {
            return MetricTypeEnum.valueOf(code.trim().toUpperCase());
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported metric type: " + code);
        }
    }
}
