package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

/**
 * MySQL 字段元数据对象。
 *
 * @author Codex
 */
@Data
public class MysqlFieldMetaDto {

    private String tableName;
    private String columnName;
    private String dataType;
    private String columnComment;
    private Integer ordinalPosition;
    private Integer isNullable;
    private String columnKey;
}
