package com.allstarlink.dashboard.module.metric.service;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.module.metric.model.request.MetricPageRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricSaveRequest;
import com.allstarlink.dashboard.module.metric.model.response.MetricDetailResponse;
import com.allstarlink.dashboard.module.metric.model.response.MetricListItemResponse;

/**
 * 指标定义服务。
 *
 * @author Melody
 */
public interface MetricService {

    PageResponse<MetricListItemResponse> list(MetricPageRequest request);

    Long create(MetricSaveRequest request);

    void update(Long id, MetricSaveRequest request);

    MetricDetailResponse detail(Long id);

    void delete(Long id);
}
