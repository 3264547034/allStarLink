package com.allstarlink.dashboard.module.dataSource.JdbcQuery.executor;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.JdbcQueryErrorCode;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.SqlSafetyValidator;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataAccessException;
import org.springframework.util.CollectionUtils;

import java.util.Collections;
import java.util.Map;

/**
 * JDBC 查询执行器模板。
 *
 * @author Melody
 */
@Slf4j
public abstract class AbstractJdbcQueryExecutor implements JdbcQueryExecutor {

    private final SqlSafetyValidator sqlSafetyValidator;

    protected AbstractJdbcQueryExecutor(SqlSafetyValidator sqlSafetyValidator) {
        this.sqlSafetyValidator = sqlSafetyValidator;
    }

    @Override
    public QueryResult execute(QueryRequest request, JdbcQueryContext context) {
        // 1. 先校验请求对象、查询上下文和 SQL 基础合法性，避免无效请求进入具体执行流程。
        validateRequest(request, context);
        sqlSafetyValidator.validate(request.getSql());
        try {
            // 2. 记录执行耗时，便于排查慢查询。
            long startTime = System.currentTimeMillis();
            QueryResult result = doExecute(request, context);
            long elapsed = System.currentTimeMillis() - startTime;
            long rowCount = result == null ? 0L : (result.getRowCount() != null ? result.getRowCount() : 0L);
            log.info("JDBC query completed, schemaId={}, engineType={}, elapsed={}ms, rowCount={}",
                    context.getSchemaId(), context.getEngineType(), elapsed, rowCount);
            if (result.getRows() == null) {
                result.setRows(Collections.emptyList());
            }
            if (result.getColumns() == null) {
                result.setColumns(Collections.emptyList());
            }
            result.setRowCount((long) result.getRows().size());
            return result;
        } catch (BusinessException exception) {
            // 3. 业务异常直接透传，保持错误码和错误信息不变。
            throw exception;
        } catch (DataAccessException exception) {
            // 4. Spring JDBC 异常统一转换为模块业务异常，对外收敛底层实现差异。
            Throwable cause = exception.getMostSpecificCause();
            String message = cause == null ? exception.getMessage() : cause.getMessage();
            throw new BusinessException(JdbcQueryErrorCode.QUERY_EXECUTION_ERROR, message);
        } catch (Exception exception) {
            // 5. 非预期异常统一兜底处理，避免底层异常类型泄露到调用方。
            throw new BusinessException(JdbcQueryErrorCode.QUERY_EXECUTION_ERROR, exception.getMessage());
        }
    }

    protected Map<String, Object> getSafeParams(QueryRequest request) {
        // 1. 无参数查询统一返回空 Map，保证底层模板调用口径一致。
        if (CollectionUtils.isEmpty(request.getParams())) {
            return Collections.emptyMap();
        }

        // 2. 有参数时直接复用调用方传入的命名参数。
        return request.getParams();
    }

    protected abstract QueryResult doExecute(QueryRequest request, JdbcQueryContext context);

    private void validateRequest(QueryRequest request, JdbcQueryContext context) {
        // 1. 请求对象不能为空。
        if (request == null) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "查询请求不能为空");
        }

        // 2. 元数据源 ID 和查询上下文不能为空，确保执行前已经完成目标数据源解析。
        if (request.getSchemaId() == null) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "schemaId 不能为空");
        }
        if (context == null || context.getEngineType() == null || context.getJdbcTemplate() == null) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "查询上下文不完整");
        }

        // 3. 分页参数必须成对出现，且取值需要满足基本约束。
        if ((request.getPageNo() == null) != (request.getPageSize() == null)) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "pageNo 和 pageSize 必须同时传入");
        }
        if (request.getPageNo() != null && request.getPageNo().intValue() < 1) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "pageNo 必须大于等于 1");
        }
        if (request.getPageSize() != null && request.getPageSize().intValue() < 1) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "pageSize 必须大于等于 1");
        }
    }
}
