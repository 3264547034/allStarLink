package com.allstarlink.dashboard.framework.errorcode;

public enum BaseErrorCode implements ErrorCode {

    SUCCESS("0", "success"),
    CLIENT_ERROR("A0001", "client error"),
    VALIDATION_ERROR("A0002", "validation error"),
    NOT_FOUND("A0003", "resource not found"),
    SERVICE_ERROR("B0001", "service error");

    private final String code;

    private final String message;

    BaseErrorCode(String code, String message) {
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
