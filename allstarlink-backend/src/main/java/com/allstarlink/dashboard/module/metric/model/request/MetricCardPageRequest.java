package com.allstarlink.dashboard.module.metric.model.request;

import lombok.Data;

import javax.validation.constraints.Max;
import javax.validation.constraints.Min;

/**
 * 指标卡列表分页查询请求。
 *
 * @author Melody
 */
@Data
public class MetricCardPageRequest {

    private long pageNo = 1L;

    private long pageSize = 20L;

    private String keyword;

    private Long metricId;

    private Integer status;

    /**
     * 计算分页偏移量。
     *
     * @return 偏移量
     */
    public long getOffset() {
        return (pageNo - 1L) * pageSize;
    }
}
