package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

/**
 * 通用表元数据对象。
 *
 * @author Melody
 */
@Data
public class TableMetaDto {

    private String tableName;

    private String tableComment;

    private Long storageSize;
}
