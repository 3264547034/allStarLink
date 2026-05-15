package com.allstarlink.dashboard.module.dashboard.model.request;

import lombok.Data;

/**
 * 指标看板分页查询请求。
 *
 * @author Melody
 */
@Data
public class DashboardPageRequest {

    private long pageNo = 1L;

    private long pageSize = 20L;

    private String keyword;

    /**
     * 计算分页偏移量。
     *
     * @return 偏移量
     */
    public long getOffset() {
        return (pageNo - 1L) * pageSize;
    }
}