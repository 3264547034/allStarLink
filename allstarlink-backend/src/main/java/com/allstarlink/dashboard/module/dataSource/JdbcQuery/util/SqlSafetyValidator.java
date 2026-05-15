package com.allstarlink.dashboard.module.dataSource.JdbcQuery.util;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

import java.util.Locale;

/**
 * 自定义 SQL 只读安全校验器。
 *
 * @author Melody
 */
@Component
public class SqlSafetyValidator {

    public void validate(String sql) {
        if (!StringUtils.hasText(sql)) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_SQL, "SQL 不能为空");
        }
        String normalizedSql = sql.trim();
        String upperSql = normalizedSql.toUpperCase(Locale.ROOT);
        if (!isReadonlyStatement(upperSql)) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_SQL, "仅支持 SELECT/SHOW/DESC/EXPLAIN 只读查询");
        }
        if (containsMultiStatement(normalizedSql)) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_SQL, "不支持执行多条 SQL");
        }
    }

    private boolean isReadonlyStatement(String sql) {
        return sql.startsWith("SELECT")
                || sql.startsWith("SHOW")
                || sql.startsWith("DESC")
                || sql.startsWith("DESCRIBE")
                || sql.startsWith("EXPLAIN");
    }

    private boolean containsMultiStatement(String sql) {
        String trimmed = sql.trim();
        if (!trimmed.contains(";")) {
            return false;
        }
        return !trimmed.endsWith(";") || trimmed.substring(0, trimmed.length() - 1).contains(";");
    }
}
