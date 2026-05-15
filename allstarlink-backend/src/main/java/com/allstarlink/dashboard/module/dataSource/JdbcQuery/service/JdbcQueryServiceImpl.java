package com.allstarlink.dashboard.module.dataSource.JdbcQuery.service;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.factory.JdbcQueryExecutorFactory;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.support.JdbcQueryContextResolver;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.Map;

/**
 * 统一 JDBC 查询服务实现。
 *
 * @author Melody
 */
@Service
@Slf4j
@RequiredArgsConstructor
public class JdbcQueryServiceImpl implements JdbcQueryService {

    private final JdbcQueryExecutorFactory jdbcQueryExecutorFactory;

    private final JdbcQueryContextResolver jdbcQueryContextResolver;

    @Override
    public QueryResult execute(QueryRequest request) {
        // 1. 先根据 schemaId 解析真实数据源上下文，获取引擎类型和目标查询配置。
        JdbcQueryContext context = jdbcQueryContextResolver.resolve(request);

        // 2. 再将解析得到的引擎类型回填到请求对象，统一交给执行器工厂做路由。
        request.setEngineType(context.getEngineType());

        // 3. 在真正执行前记录最终 SQL 和参数，便于排查指标执行问题。
        log.info("Execute JDBC query, schemaId={}, engineType={}, sql={}, params={}",
                request.getSchemaId(),
                request.getEngineType(),
                request.getSql(),
                request.getParams());

        // 4. 最后委派具体执行器完成查询，保持服务层入口统一。
        return jdbcQueryExecutorFactory.getExecutor(context.getEngineType()).execute(request, context);
    }

    @Override
    public QueryResult execute(Long schemaId, String sql) {
        return execute(schemaId, sql, null);
    }

    @Override
    public QueryResult execute(Long schemaId, String sql, Map<String, Object> params) {
        // 1. 先按统一请求对象封装调用参数，避免重载入口各自维护独立逻辑。
        QueryRequest request = new QueryRequest();
        request.setSchemaId(schemaId);
        request.setSql(sql);
        request.setParams(params);

        // 2. 再统一收敛到主执行入口，复用上下文解析和执行器路由逻辑。
        return execute(request);
    }
}
