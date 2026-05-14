package com.allstarlink.dashboard.module.meta.model.request;

import lombok.Data;

import javax.validation.constraints.Max;
import javax.validation.constraints.Min;

/**
 * 元数据表分页查询请求。
 *
 * @author Melody
 */
@Data
public class MetaTablePageRequest {

    private long pageNo = 1L;

    private long pageSize = 20L;

    private Long schemaId;

    private String keyword;

    private Integer status;

    private Integer isDeleted;

    /**
     * 计算分页偏移量。
     *
     * @return 偏移量
     */
    public long getOffset() {
        return (pageNo - 1L) * pageSize;
    }
}
