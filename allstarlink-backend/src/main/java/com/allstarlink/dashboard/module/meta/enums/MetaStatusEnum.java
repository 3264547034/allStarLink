package com.allstarlink.dashboard.module.meta.enums;

import cn.hutool.core.util.ObjectUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;

/**
 * 元数据状态枚举。
 *
 * @author Melody
 */
public enum MetaStatusEnum {

    ENABLED(1, "启用"),
    DISABLED(0, "停用"),
    ANALYZABLE(3, "可分析");

    private final Integer code;

    private final String desc;

    MetaStatusEnum(Integer code, String desc) {
        this.code = code;
        this.desc = desc;
    }

    public Integer code() {
        return code;
    }

    public String desc() {
        return desc;
    }

    public static boolean isAnalyzable(Integer code) {
        return ObjectUtil.equal(ANALYZABLE.code, code);
    }

    public static void validate(Integer code, String fieldName) {
        // 1. 先校验状态值是否为空，避免更新请求写入空状态破坏语义。
        if (code == null) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, fieldName + " status cannot be null");
        }

        // 2. 再校验状态值是否在枚举范围内，统一阻断非法状态写入。
        for (MetaStatusEnum value : values()) {
            if (ObjectUtil.equal(value.code, code)) {
                return;
            }
        }
        throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, fieldName + " status is invalid: " + code);
    }
}
