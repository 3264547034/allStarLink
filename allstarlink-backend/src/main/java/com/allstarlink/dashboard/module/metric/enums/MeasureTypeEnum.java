package com.allstarlink.dashboard.module.metric.enums;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;

/**
 * 聚合方式枚举。
 *
 * @author Melody
 */
public enum MeasureTypeEnum {

    SUM,
    AVG,
    COUNT,
    DISTINCT_COUNT,
    MAX,
    MIN;

    public static MeasureTypeEnum fromCode(String code) {
        // 1. 先校验聚合方式是否为空，避免原子指标生成 SQL 时缺少核心语义。
        if (StrUtil.isBlank(code)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "measureType cannot be blank");
        }

        // 2. 再统一转换为枚举，非法类型通过业务异常返回给调用方。
        try {
            return MeasureTypeEnum.valueOf(code.trim().toUpperCase());
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "unsupported measure type: " + code);
        }
    }
}
