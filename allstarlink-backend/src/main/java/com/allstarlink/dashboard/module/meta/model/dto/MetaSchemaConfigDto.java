package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

import java.util.Map;

/**
 * 元数据源连接配置对象。
 *
 * @author Melody
 */
@Data
public class MetaSchemaConfigDto {

    private String host;
    private Integer port;
    private String username;
    private String password;
    private String databaseName;
    private Map<String, Object> params;
}
