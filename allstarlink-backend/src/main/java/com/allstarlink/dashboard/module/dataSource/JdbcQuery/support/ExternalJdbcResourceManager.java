package com.allstarlink.dashboard.module.dataSource.JdbcQuery.support;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcDataSourceMetaDto;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.JdbcQueryErrorCode;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import com.allstarlink.dashboard.module.meta.support.MetaSchemaJdbcSupport;
import com.zaxxer.hikari.HikariDataSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import javax.sql.DataSource;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 外部 JDBC 资源管理器。
 *
 * @author Codex
 */
@Component
public class ExternalJdbcResourceManager {

    private final Map<Long, CachedJdbcResource> resourceCache = new ConcurrentHashMap<Long, CachedJdbcResource>();

    private final MetaSchemaJdbcSupport metaSchemaJdbcSupport;

    public ExternalJdbcResourceManager(MetaSchemaJdbcSupport metaSchemaJdbcSupport) {
        this.metaSchemaJdbcSupport = metaSchemaJdbcSupport;
    }

    /**
     * 获取目标数据源查询模板。
     *
     * @param dataSourceMeta 查询专用数据源元信息
     * @return 命名参数查询模板
     */
    public NamedParameterJdbcTemplate getJdbcTemplate(JdbcDataSourceMetaDto dataSourceMeta) {
        // 1. 先根据元数据源配置生成当前版本指纹，用于判断缓存资源是否需要重建。
        String configFingerprint = buildConfigFingerprint(dataSourceMeta);
        CachedJdbcResource cachedResource = resourceCache.get(dataSourceMeta.getSchemaId());
        if (cachedResource != null && configFingerprint.equals(cachedResource.getConfigFingerprint())) {
            return cachedResource.getJdbcTemplate();
        }

        // 2. 若缓存不存在或配置已变更，则进入同步创建流程，确保同一数据源只重建一次。
        synchronized (this) {
            cachedResource = resourceCache.get(dataSourceMeta.getSchemaId());
            if (cachedResource != null && configFingerprint.equals(cachedResource.getConfigFingerprint())) {
                return cachedResource.getJdbcTemplate();
            }

            CachedJdbcResource newResource = createJdbcResource(dataSourceMeta, configFingerprint);
            CachedJdbcResource oldResource = resourceCache.put(dataSourceMeta.getSchemaId(), newResource);
            closeQuietly(oldResource);
            return newResource.getJdbcTemplate();
        }
    }

    private String buildConfigFingerprint(JdbcDataSourceMetaDto dataSourceMeta) {
        return dataSourceMeta.getEngineType() + "|" + dataSourceMeta.getConf();
    }

    private CachedJdbcResource createJdbcResource(JdbcDataSourceMetaDto dataSourceMeta,
                                                  String configFingerprint) {
        // 1. 先解析连接配置，并基于引擎类型创建对应的数据源实例。
        MetaSchemaConfigDto config = metaSchemaJdbcSupport.parseConfig(dataSourceMeta.getConf());
        HikariDataSource dataSource = createDataSource(dataSourceMeta, config);

        // 2. 再基于数据源构建命名参数查询模板，封装成缓存资源对象供后续复用。
        CachedJdbcResource resource = new CachedJdbcResource();
        resource.setConfigFingerprint(configFingerprint);
        resource.setDataSource(dataSource);
        resource.setJdbcTemplate(new NamedParameterJdbcTemplate(dataSource));
        return resource;
    }

    private HikariDataSource createDataSource(JdbcDataSourceMetaDto dataSourceMeta,
                                              MetaSchemaConfigDto config) {
        // 1. 当前阶段仅实现 MySQL 连接创建，其他引擎统一走受控异常出口。
        if (EngineType.MYSQL != dataSourceMeta.getEngineType()) {
            throw new BusinessException(JdbcQueryErrorCode.UNSUPPORTED_ENGINE, "暂不支持的数据源引擎: " + dataSourceMeta.getEngineType());
        }

        // 2. 构建连接池参数，保证查询场景下的连接复用和基本稳定性。
        HikariDataSource dataSource = new HikariDataSource();
        dataSource.setDriverClassName("com.mysql.cj.jdbc.Driver");
        dataSource.setJdbcUrl(metaSchemaJdbcSupport.buildMysqlJdbcUrl(dataSourceMeta.getSchemaName(), config));
        dataSource.setUsername(config.getUsername());
        dataSource.setPassword(config.getPassword());
        dataSource.setPoolName("jdbc-query-" + dataSourceMeta.getSchemaId());
        dataSource.setMaximumPoolSize(5);
        dataSource.setMinimumIdle(1);
        dataSource.setConnectionTimeout(30000L);
        dataSource.setValidationTimeout(5000L);
        dataSource.setIdleTimeout(300000L);
        dataSource.setMaxLifetime(540000L);
        dataSource.setKeepaliveTime(120000L);
        return dataSource;
    }

    private void closeQuietly(CachedJdbcResource resource) {
        // 1. 旧缓存不存在时直接返回，无需继续处理。
        if (resource == null) {
            return;
        }

        // 2. 旧缓存存在时关闭底层连接池，避免配置切换后残留无效连接。
        DataSource dataSource = resource.getDataSource();
        if (dataSource instanceof HikariDataSource) {
            ((HikariDataSource) dataSource).close();
        }
    }
}
