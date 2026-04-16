package com.allstarlink.dashboard.framework.exception;

import com.allstarlink.dashboard.framework.errorcode.ErrorCode;

public class BusinessException extends RuntimeException {

    private final String errorCode;

    private final String errorMessage;

    public BusinessException(ErrorCode errorCode) {
        super(errorCode.message());
        this.errorCode = errorCode.code();
        this.errorMessage = errorCode.message();
    }

    public BusinessException(ErrorCode errorCode, String errorMessage) {
        super(errorMessage);
        this.errorCode = errorCode.code();
        this.errorMessage = errorMessage;
    }

    public String getErrorCode() {
        return errorCode;
    }

    public String getErrorMessage() {
        return errorMessage;
    }
}
