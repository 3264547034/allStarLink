package com.allstarlink.dashboard.module.metric.enums;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;

/**
 * 指标维度和过滤配置中的数据类型枚举。
 *
 * @author Melody
 */
public enum MetricDataTypeEnum {

    STRING,
    NUMBER,
    DATETIME,
    BOOLEAN;

    public static MetricDataTypeEnum fromCode(String code) {
        // 1. 先校验数据类型是否传入，避免配置对象出现空分支。
        if (StrUtil.isBlank(code)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric dataType cannot be blank");
        }

        // 2. 再统一收敛为受控枚举，确保过滤和维度配置只接受约定值。
        try {
            return MetricDataTypeEnum.valueOf(code.trim().toUpperCase());
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported metric dataType: " + code);
        }
    }
}
