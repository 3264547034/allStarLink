package com.allstarlink.dashboard.module.meta.model.entity;

import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据字段数据对象。
 *
 * @author Melody
 */
@Data
@TableName("meta_field")
public class MetaFieldDO {

    private Long id;
    private Long tableId;
    private String tableName;
    private String name;
    private String nameZh;
    private String dataType;
    private String columnComment;
    private String description;
    private Integer status;
    private Integer ordinalPosition;
    private Integer isNullable;
    private String columnKey;
    private LocalDateTime syncTime;
    private Integer isDeleted;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
