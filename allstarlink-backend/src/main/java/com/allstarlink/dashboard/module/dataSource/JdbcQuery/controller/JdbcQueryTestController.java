package com.allstarlink.dashboard.module.dataSource.JdbcQuery.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.service.JdbcQueryService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * JDBC 查询测试控制器。
 *
 * @author Melody
 */
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/jdbc-query/test")
public class JdbcQueryTestController {

    private final JdbcQueryService jdbcQueryService;

    /**
     * 执行 JDBC 查询测试接口。
     *
     * @param request 查询请求
     * @return 查询结果
     */
    @PostMapping("/execute")
    public Result<QueryResult> execute(@RequestBody QueryRequest request) {
        // 1. 直接透传查询请求到服务层，便于联调整条动态数据源查询链路。
        QueryResult queryResult = jdbcQueryService.execute(request);

        // 2. 使用项目统一返回体包装查询结果，保持接口输出格式一致。
        return Results.success(queryResult);
    }
}
