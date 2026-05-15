package com.allstarlink.dashboard.module.metric.model.request;

import lombok.Data;

import javax.validation.constraints.Max;
import javax.validation.constraints.Min;

/**
 * 指标列表分页查询请求。
 *
 * @author Melody
 */
@Data
public class MetricPageRequest {
    private long pageNo = 1L;

    private long pageSize = 20L;

    private String keyword;

    private Long schemaId;

    private String type;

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
