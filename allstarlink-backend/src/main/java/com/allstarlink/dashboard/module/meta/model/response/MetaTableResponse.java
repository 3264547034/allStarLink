package com.allstarlink.dashboard.module.meta.model.response;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据表响应。
 *
 * @author Melody
 */
@Data
public class MetaTableResponse {

    private Long id;
    private Long schemaId;
    private String name;
    private String nameZh;
    private String tableComment;
    private Long storageSize;
    private String description;
    private Integer status;
    private LocalDateTime syncTime;
    private Integer isDeleted;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
