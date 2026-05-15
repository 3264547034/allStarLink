package com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain;

import com.allstarlink.dashboard.module.meta.enums.EngineType;
import lombok.Data;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

/**
 * JDBC 查询上下文。
 *
 * @author Melody
 */
@Data
public class JdbcQueryContext {

    /**
     * 元数据源 ID。
     */
    private Long schemaId;

    /**
     * 真实数据源引擎类型。
     */
    private EngineType engineType;

    /**
     * 查询专用数据源元信息。
     */
    private JdbcDataSourceMetaDto dataSourceMeta;

    /**
     * 目标数据源查询模板。
     */
    private NamedParameterJdbcTemplate jdbcTemplate;
}
