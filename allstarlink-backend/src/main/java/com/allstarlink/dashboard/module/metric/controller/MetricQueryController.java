package com.allstarlink.dashboard.module.metric.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardExecuteRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricExecuteRequest;
import com.allstarlink.dashboard.module.metric.service.MetricQueryService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

/**
 * 指标查询控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/metric-query")
public class MetricQueryController {

    private final MetricQueryService metricQueryService;

    /**
     * 执行指标查询。
     *
     * @param request 指标查询请求
     * @return 查询结果
     */
    @PostMapping("/metrics/execute")
    public Result<QueryResult> executeMetric(@Valid @RequestBody MetricExecuteRequest request) {
        return Results.success(metricQueryService.executeMetric(request));
    }

    /**
     * 执行指标卡查询。
     *
     * @param request 指标卡查询请求
     * @return 查询结果
     */
    @PostMapping("/metric-cards/execute")
    public Result<QueryResult> executeMetricCard(@Valid @RequestBody MetricCardExecuteRequest request) {
        return Results.success(metricQueryService.executeMetricCard(request));
    }
}
