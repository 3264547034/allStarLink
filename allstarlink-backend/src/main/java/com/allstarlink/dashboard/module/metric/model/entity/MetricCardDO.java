package com.allstarlink.dashboard.module.metric.model.entity;

import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 指标卡实体。
 *
 * @author Melody
 */
@Data
@TableName("metric_card")
public class MetricCardDO {

    private Long id;
    private String sourceConfig;
    private String name;
    private String nameZh;
    private Long metricId;
    private String dimensionConf;
    private String filterConfig;
    private String description;
    private Integer status;
    private Integer delFlag;
    private String dateCondition;
    private Integer hasDateCondition;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
