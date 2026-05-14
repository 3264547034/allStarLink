package com.allstarlink.dashboard.module.metric.service;

import com.allstarlink.dashboard.module.metric.model.request.SqlPreviewRequest;
import com.allstarlink.dashboard.module.metric.model.response.SqlPreviewResponse;

/**
 * SQL 指标预览服务。
 *
 * @author Melody
 */
public interface MetricSqlPreviewService {

    /**
     * 预览 SQL：校验合法性并提取字段信息。
     *
     * @param request SQL 预览请求
     * @return 预览结果
     */
    SqlPreviewResponse preview(SqlPreviewRequest request);
}