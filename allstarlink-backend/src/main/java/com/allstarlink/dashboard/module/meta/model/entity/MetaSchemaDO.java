package com.allstarlink.dashboard.module.meta.model.entity;

import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据源数据对象。
 *
 * @author Melody
 */
@Data
@TableName("meta_schema")
public class MetaSchemaDO {

    private Long id;
    private String name;
    private String engine;
    private String nameZh;
    private String conf;
    private Integer status;
    private LocalDateTime syncTime;
    private String syncStatus;
    private String syncMessage;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
