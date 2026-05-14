package com.allstarlink.dashboard.module.metric.model.request;

import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSqlConfDto;
import lombok.Data;

import javax.validation.constraints.NotBlank;
import java.util.List;

/**
 * 指标保存请求。
 *
 * @author Melody
 */
@Data
public class MetricSaveRequest {

    @NotBlank(message = "name cannot be blank")
    private String name;

    private String nameZh;

    private Long schemaId;

    private List<Long> tableIds;

    private String tableName;

    @NotBlank(message = "type cannot be blank")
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
}
