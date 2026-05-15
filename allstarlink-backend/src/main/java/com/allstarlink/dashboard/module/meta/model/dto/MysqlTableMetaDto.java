package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

/**
 * MySQL 表元数据对象。
 *
 * @author Melody
 */
@Data
public class MysqlTableMetaDto {

    private String tableName;
    private String tableComment;
    private Long storageSize;
}
