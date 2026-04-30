package com.allstarlink.dashboard.module.meta.model.request;

import lombok.Data;

/**
 * 元数据表更新请求。
 *
 * @author Codex
 */
@Data
public class MetaTableUpdateRequest {
    private String nameZh;
    private String description;
    private Integer status;
}
