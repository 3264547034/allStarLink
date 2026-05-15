package com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain;

import com.allstarlink.dashboard.module.meta.enums.EngineType;
import lombok.Data;

/**
 * 查询专用数据源元信息。
 *
 * @author Melody
 */
@Data
public class JdbcDataSourceMetaDto {

    /**
     * 元数据源 ID。
     */
    private Long schemaId;

    /**
     * 元数据源名称。
     */
    private String schemaName;

    /**
     * 数据源引擎类型。
     */
    private EngineType engineType;

    /**
     * 数据源启用状态。
     */
    private Integer status;

    /**
     * 原始连接配置 JSON。
     */
    private String conf;
}
