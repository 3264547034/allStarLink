package com.allstarlink.dashboard.module.meta.model.response;

import com.allstarlink.dashboard.module.metric.enums.MetricDataTypeEnum;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据字段响应。
 *
 * @author Melody
 */
@Data
public class MetaFieldResponse {

    private Long id;
    private Long tableId;
    private String tableName;
    private String name;
    private String nameZh;
    private String dataType;
    private MetricDataTypeEnum metricDataType;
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
