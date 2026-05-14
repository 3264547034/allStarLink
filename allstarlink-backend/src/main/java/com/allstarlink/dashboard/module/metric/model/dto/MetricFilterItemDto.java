package com.allstarlink.dashboard.module.metric.model.dto;

import com.allstarlink.dashboard.module.metric.enums.MetricDataTypeEnum;
import lombok.Data;

import java.util.List;

/**
 * 指标过滤项配置。
 *
 * @author Melody
 */
@Data
public class MetricFilterItemDto {

    private Long fieldId;

    private String fieldName;

    private String fieldNameZh;

    private String opt;

    private List<Object> value;

    private MetricDataTypeEnum dataType;
}
