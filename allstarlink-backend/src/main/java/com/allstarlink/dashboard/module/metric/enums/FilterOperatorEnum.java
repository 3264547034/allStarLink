package com.allstarlink.dashboard.module.metric.enums;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;

/**
 * 过滤操作符枚举。
 *
 * @author Melody
 */
public enum FilterOperatorEnum {

    EQ,
    NE,
    GT,
    LT,
    GE,
    LE,
    BETWEEN,
    IN,
    NOT_IN,
    LIKE,
    IS_NULL,
    IS_NOT_NULL;

    public static FilterOperatorEnum fromCode(String code) {
        // 1. 先校验操作符是否传入，避免条件构造阶段出现空分支。
        if (StrUtil.isBlank(code)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "filter operator cannot be blank");
        }

        // 2. 再统一收敛为受控枚举，并兼容历史错误拼写 BETWEENT。
        try {
            String normalizedCode = code.trim().toUpperCase();
            if ("BETWEENT".equals(normalizedCode)) {
                normalizedCode = BETWEEN.name();
            }
            return FilterOperatorEnum.valueOf(normalizedCode);
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported filter operator: " + code);
        }
    }
}
