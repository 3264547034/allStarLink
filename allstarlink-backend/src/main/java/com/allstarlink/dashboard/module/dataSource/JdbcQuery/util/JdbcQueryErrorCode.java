package com.allstarlink.dashboard.module.dataSource.JdbcQuery.util;

import com.allstarlink.dashboard.framework.errorcode.ErrorCode;

/**
 * JDBC 查询模块错误码。
 *
 * @author Melody
 */
public enum JdbcQueryErrorCode implements ErrorCode {

    INVALID_REQUEST("J0001", "invalid jdbc query request"),
    UNSUPPORTED_ENGINE("J0002", "unsupported query engine"),
    INVALID_SQL("J0003", "invalid sql"),
    QUERY_EXECUTION_ERROR("J0004", "jdbc query execution error"),
    DATA_SOURCE_NOT_FOUND("J0005", "data source not found"),
    DATA_SOURCE_DISABLED("J0006", "data source disabled"),
    INVALID_DATA_SOURCE_CONFIG("J0007", "invalid data source config");

    private final String code;

    private final String message;

    JdbcQueryErrorCode(String code, String message) {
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
