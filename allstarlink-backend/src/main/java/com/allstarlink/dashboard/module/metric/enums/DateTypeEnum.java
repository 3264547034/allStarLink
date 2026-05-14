package com.allstarlink.dashboard.module.metric.enums;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;

/**
 * 时间范围类型枚举。
 *
 * @author Melody
 */
public enum DateTypeEnum {

    TODAY,
    LAST_7DAYS,
    LAST_MONTH,
    LAST_YEAR,
    CUSTOM;

    public static DateTypeEnum fromCode(String code) {
        // 1. 先校验时间类型是否为空，避免后续无法解析时间边界。
        if (StrUtil.isBlank(code)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "dateType cannot be blank");
        }

        // 2. 再转换为统一枚举，非法值收敛为业务异常。
        try {
            return DateTypeEnum.valueOf(code.trim().toUpperCase());
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported date type: " + code);
        }
    }
}
