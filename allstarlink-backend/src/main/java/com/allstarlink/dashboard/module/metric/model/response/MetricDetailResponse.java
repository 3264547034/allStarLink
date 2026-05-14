package com.allstarlink.dashboard.module.metric.model.response;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSqlConfDto;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 指标详情响应。
 *
 * @author Melody
 */
@Data
public class MetricDetailResponse {

    private Long id;
    private String name;
    private String nameZh;
    private Long schemaId;
    private List<Long> tableIds;
    private String tableName;
    private String type;
    private MetricSqlConfDto sqlConf;
    private String measureType;
    private List<Long> parentIds;
    private String expression;
    private List<Long> fieldIds;
    private MetricFilterConfigDto filterConfig;
    private MetricDateConditionDto dateCondition;
    private Boolean hasDateCondition;
    private String description;
    private Integer status;
    private Integer delFlag;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
