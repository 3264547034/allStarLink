package com.allstarlink.dashboard.module.metric.support;

import com.allstarlink.dashboard.framework.errorcode.ErrorCode;

/**
 * 指标模块错误码。
 *
 * @author Melody
 */
public enum MetricErrorCode implements ErrorCode {

    INVALID_METRIC_CONFIG("M0001", "invalid metric config"),
    METRIC_NOT_FOUND("M0002", "metric not found"),
    METRIC_CARD_NOT_FOUND("M0003", "metric card not found"),
    METRIC_EXECUTION_ERROR("M0004", "metric execution error");

    private final String code;

    private final String message;

    MetricErrorCode(String code, String message) {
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
