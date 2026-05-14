package com.allstarlink.dashboard.module.metric.model.dto;

import com.allstarlink.dashboard.module.metric.enums.MetricDataTypeEnum;
import lombok.Data;

/**
 * 指标卡维度项配置。
 *
 * @author Melody
 */
@Data
public class MetricDimensionItemDto {

    private Long fieldId;

    private String fieldName;

    private String fieldNameZh;

    private MetricDataTypeEnum dataType;
}
