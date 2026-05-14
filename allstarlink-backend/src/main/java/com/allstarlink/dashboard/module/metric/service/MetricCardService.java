package com.allstarlink.dashboard.module.metric.service;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardPageRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardSaveRequest;
import com.allstarlink.dashboard.module.metric.model.response.MetricCardDetailResponse;
import com.allstarlink.dashboard.module.metric.model.response.MetricCardListItemResponse;

/**
 * 指标卡服务。
 *
 * @author Melody
 */
public interface MetricCardService {

    PageResponse<MetricCardListItemResponse> list(MetricCardPageRequest request);

    Long create(MetricCardSaveRequest request);

    void update(Long id, MetricCardSaveRequest request);

    MetricCardDetailResponse detail(Long id);

    void delete(Long id);
}
