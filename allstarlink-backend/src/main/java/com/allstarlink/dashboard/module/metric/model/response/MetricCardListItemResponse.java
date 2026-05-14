package com.allstarlink.dashboard.module.metric.model.response;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * 指标卡列表项响应。
 *
 * @author Melody
 */
@Data
public class MetricCardListItemResponse {

    private Long id;
    private String name;
    private String nameZh;
    private Long metricId;
    private Boolean hasDateCondition;
    private String description;
    private Integer status;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
