package com.allstarlink.dashboard.module.meta.enums;

/**
 * 删除标记枚举。
 *
 * @author Melody
 */
public enum DelFlagEnum {

    NORMAL(0),
    DELETED(1);

    private final Integer code;

    DelFlagEnum(Integer code) {
        this.code = code;
    }

    public Integer code() {
        return code;
    }
}
