package com.allstarlink.dashboard.module.metric.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.metric.model.request.SqlPreviewRequest;
import com.allstarlink.dashboard.module.metric.model.response.SqlPreviewResponse;
import com.allstarlink.dashboard.module.metric.service.MetricSqlPreviewService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

/**
 * SQL 指标控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/metric-sql")
public class MetricSqlController {

    private final MetricSqlPreviewService metricSqlPreviewService;

    /**
     * 预览 SQL：校验合法性并提取字段信息。
     *
     * @param request SQL 预览请求
     * @return 预览结果（包含字段列表和示例数据）
     */
    @PostMapping("/preview")
    public Result<SqlPreviewResponse> preview(@Valid @RequestBody SqlPreviewRequest request) {
        return Results.success(metricSqlPreviewService.preview(request));
    }
}
