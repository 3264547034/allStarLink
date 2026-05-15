package com.allstarlink.dashboard.module.metric.model.entity;

import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 指标定义实体。
 *
 * @author Melody
 */
@Data
@TableName("metric")
public class MetricDO {

    private Long id;
    private String name;
    private String nameZh;
    private Long schemaId;
    private String tableIds;
    private String tableName;
    private String type;
    private String sqlConf;
    private String measureType;
    private String parentIds;
    private String expression;
    private String fieldIds;
    private String filterConfig;
    private String dateCondition;
    private Integer hasDateCondition;
    private String description;
    private Integer status;
    private Integer delFlag;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
