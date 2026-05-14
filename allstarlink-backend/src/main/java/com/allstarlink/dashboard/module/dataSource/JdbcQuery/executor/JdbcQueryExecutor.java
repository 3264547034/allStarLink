package com.allstarlink.dashboard.module.dataSource.JdbcQuery.executor;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.meta.enums.EngineType;

/**
 * JDBC 查询执行器。
 *
 * @author Melody
 */
public interface JdbcQueryExecutor {

    /**
     * 当前执行器支持的数据源类型。
     *
     * @return 数据源类型
     */
    EngineType supportType();

    /**
     * 执行查询。
     *
     * @param request 查询请求
     * @param context 查询上下文
     * @return 查询结果
     */
    QueryResult execute(QueryRequest request, JdbcQueryContext context);
}
