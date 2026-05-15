package com.allstarlink.dashboard.module.dataSource.JdbcQuery.support;

import lombok.Data;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

import javax.sql.DataSource;

/**
 * JDBC 缓存资源。
 *
 * @author Melody
 */
@Data
public class CachedJdbcResource {

    /**
     * 配置指纹。
     */
    private String configFingerprint;

    /**
     * 数据源实例。
     */
    private DataSource dataSource;

    /**
     * 查询模板。
     */
    private NamedParameterJdbcTemplate jdbcTemplate;
}
