package com.allstarlink.dashboard.module.meta.model.entity;

import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据表数据对象。
 *
 * @author Melody
 */
@Data
@TableName("meta_table")
public class MetaTableDO {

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
