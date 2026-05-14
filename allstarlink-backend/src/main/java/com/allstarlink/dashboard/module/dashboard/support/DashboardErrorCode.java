package com.allstarlink.dashboard.module.dashboard.support;

import com.allstarlink.dashboard.framework.errorcode.ErrorCode;

/**
 * 指标看板错误码。
 *
 * @author Melody
 */
public enum DashboardErrorCode implements ErrorCode {

    DASHBOARD_NOT_FOUND("D0001", "dashboard not found");

    private final String code;
    private final String message;

    DashboardErrorCode(String code, String message) {
        this.code = code;
        this.message = message;
    }

    @Override
    public String code() {
        return code;
    }

    @Override
    public String message() {
        return message;
    }
}