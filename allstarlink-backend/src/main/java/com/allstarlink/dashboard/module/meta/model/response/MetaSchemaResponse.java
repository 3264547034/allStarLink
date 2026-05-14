package com.allstarlink.dashboard.module.meta.model.response;

import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据源响应。
 *
 * @author Melody
 */
@Data
public class MetaSchemaResponse {

    private Long id;
    private String name;
    private String nameZh;
    private String engine;
    private Integer status;
    private MetaSchemaConfigDto schemaConfig;
    private LocalDateTime syncTime;
    private String syncStatus;
    private String syncMessage;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
