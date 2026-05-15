package com.allstarlink.dashboard.module.meta.model.request;

import lombok.Data;

/**
 * 元数据源分页查询请求。
 *
 * @author Melody
 */
@Data
public class MetaSchemaPageRequest {

    private long pageNo = 1L;

    private long pageSize = 20L;

    private String keyword;

    private String engine;

    private Integer status;

    public long getOffset() {
        return (pageNo - 1L) * pageSize;
    }
}
