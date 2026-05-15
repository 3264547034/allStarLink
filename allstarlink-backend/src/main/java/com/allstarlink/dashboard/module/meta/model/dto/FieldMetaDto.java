package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

/**
 * 通用字段元数据对象。
 *
 * @author Melody
 */
@Data
public class FieldMetaDto {

    private String tableName;

    private String columnName;

    private String dataType;

    private String columnComment;

    private Integer ordinalPosition;

    private Integer isNullable;

    private String columnKey;
}
