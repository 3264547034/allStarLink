package com.allstarlink.dashboard.framework.web;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public Result<Void> handleMethodArgumentNotValidException(MethodArgumentNotValidException exception) {
        FieldError fieldError = exception.getBindingResult().getFieldError();
        String message = fieldError != null ? fieldError.getDefaultMessage() : BaseErrorCode.VALIDATION_ERROR.message();
        return Results.failure(BaseErrorCode.VALIDATION_ERROR.code(), message);
    }

    @ExceptionHandler(BusinessException.class)
    public Result<Void> handleBusinessException(BusinessException exception) {
        log.warn("Business exception: code={}, message={}", exception.getErrorCode(), exception.getErrorMessage());
        return Results.failure(exception);
    }

    @ExceptionHandler(Throwable.class)
    public Result<Void> handleThrowable(Throwable throwable) {
        log.error("Unhandled exception", throwable);
        return Results.failure();
    }
}
