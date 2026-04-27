package com.allstarlink.dashboard.module.dataSource.JdbcQuery.service;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.factory.JdbcQueryExecutorFactory;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.Map;

/**
 * 统一 JDBC 查询服务实现。
 *
 * @author Codex
 */
@Service
@RequiredArgsConstructor
public class JdbcQueryServiceImpl implements JdbcQueryService {

    private final JdbcQueryExecutorFactory jdbcQueryExecutorFactory;

    @Override
    public QueryResult execute(QueryRequest request) {
        return jdbcQueryExecutorFactory.getExecutor(request.getEngineType()).execute(request);
    }

    @Override
    public QueryResult execute(EngineType engineType, String sql) {
        return execute(engineType, sql, null);
    }

    @Override
    public QueryResult execute(EngineType engineType, String sql, Map<String, Object> params) {
        QueryRequest request = new QueryRequest();
        request.setEngineType(engineType);
        request.setSql(sql);
        request.setParams(params);
        return execute(request);
    }
}
