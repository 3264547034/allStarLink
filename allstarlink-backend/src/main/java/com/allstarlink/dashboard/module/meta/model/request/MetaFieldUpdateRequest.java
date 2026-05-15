package com.allstarlink.dashboard.module.meta.model.request;

import lombok.Data;

/**
 * 元数据字段更新请求。
 *
 * @author Melody
 */
@Data
public class MetaFieldUpdateRequest {

    private String nameZh;

    private String description;

    private Integer status;
}
