package com.allstarlink.dashboard.module.dataSource.JdbcQuery.service;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.meta.enums.EngineType;

import java.util.Map;

/**
 * 统一 JDBC 查询服务。
 *
 * @author Codex
 */
public interface JdbcQueryService {

    /**
     * 执行统一查询请求。
     *
     * @param request 查询请求
     * @return 查询结果
     */
    QueryResult execute(QueryRequest request);

    /**
     * 执行无参数查询。
     *
     * @param engineType 数据源引擎
     * @param sql 查询 SQL
     * @return 查询结果
     */
    QueryResult execute(EngineType engineType, String sql);

    /**
     * 执行带参数查询。
     *
     * @param engineType 数据源引擎
     * @param sql 查询 SQL
     * @param params 命名参数
     * @return 查询结果
     */
    QueryResult execute(EngineType engineType, String sql, Map<String, Object> params);
}
