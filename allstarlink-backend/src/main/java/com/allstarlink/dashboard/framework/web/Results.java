package com.allstarlink.dashboard.framework.web;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;

public final class Results {

    private Results() {
    }

    public static Result<Void> success() {
        return new Result<Void>()
                .setCode(BaseErrorCode.SUCCESS.code())
                .setMessage(BaseErrorCode.SUCCESS.message());
    }

    public static <T> Result<T> success(T data) {
        return new Result<T>()
                .setCode(BaseErrorCode.SUCCESS.code())
                .setMessage(BaseErrorCode.SUCCESS.message())
                .setData(data);
    }

    public static <T> Result<T> success(String message, T data) {
        return new Result<T>()
                .setCode(BaseErrorCode.SUCCESS.code())
                .setMessage(message)
                .setData(data);
    }

    public static Result<Void> failure() {
        return new Result<Void>()
                .setCode(BaseErrorCode.SERVICE_ERROR.code())
                .setMessage(BaseErrorCode.SERVICE_ERROR.message());
    }

    public static Result<Void> failure(String code, String message) {
        return new Result<Void>()
                .setCode(code)
                .setMessage(message);
    }

    public static Result<Void> failure(BusinessException exception) {
        return failure(exception.getErrorCode(), exception.getErrorMessage());
    }
}
