package com.allstarlink.dashboard.module.meta.support;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.JdbcQueryErrorCode;
import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

import java.util.Map;

/**
 * 元数据源 JDBC 支撑组件。
 *
 * @author Melody
 */
@Component
public class MetaSchemaJdbcSupport {

    private final ObjectMapper objectMapper;

    public MetaSchemaJdbcSupport(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    /**
     * 解析元数据源连接配置。
     *
     * @param conf 配置 JSON
     * @return 连接配置对象
     */
    public MetaSchemaConfigDto parseConfig(String conf) {
        // 1. 先将 JSON 配置解析为统一 DTO，避免后续多处重复解析。
        try {
            MetaSchemaConfigDto config = objectMapper.readValue(conf, MetaSchemaConfigDto.class);
            validateConfig(config);
            return config;
        } catch (BusinessException exception) {
            throw exception;
        } catch (Exception exception) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_DATA_SOURCE_CONFIG, "数据源连接配置解析失败");
        }
    }

    /**
     * 构建 MySQL JDBC 连接地址。
     *
     * @param schemaName 目标库名
     * @param config 连接配置
     * @return JDBC 地址
     */
    public String buildMysqlJdbcUrl(String schemaName, MetaSchemaConfigDto config) {
        // 1. 先拼接统一使用的 MySQL 基础连接参数，保证时区和编码行为一致。
        StringBuilder builder = new StringBuilder("jdbc:mysql://")
                .append(config.getHost())
                .append(":")
                .append(config.getPort())
                .append("/")
                .append(resolveDatabaseName(schemaName, config))
                .append("?useSSL=false")
                .append("&allowPublicKeyRetrieval=true")
                .append("&serverTimezone=UTC")
                .append("&characterEncoding=utf8");

        // 2. 再追加元数据源声明的扩展连接参数，兼容未来更细粒度的连接配置。
        appendJdbcParams(builder, config.getParams(), "&");
        return builder.toString();
    }

    /**
     * 构建 ClickHouse JDBC 连接地址。
     *
     * @param schemaName 目标库名
     * @param config 连接配置
     * @return JDBC 地址
     */
    public String buildClickHouseJdbcUrl(String schemaName, MetaSchemaConfigDto config) {
        // 1. 先拼接 ClickHouse 基础连接地址，并统一落到目标 database 维度。
        StringBuilder builder = new StringBuilder("jdbc:clickhouse://")
                .append(config.getHost())
                .append(":")
                .append(config.getPort())
                .append("/")
                .append(resolveDatabaseName(schemaName, config))
                .append("?socket_timeout=30000&compress=0");

        // 2. 再追加可选扩展参数，兼容压缩、时区和 HTTP 参数等后续扩展场景。
        appendJdbcParams(builder, config.getParams(), "&");
        return builder.toString();
    }

    /**
     * 解析最终使用的数据库名。
     *
     * @param schemaName 元数据源名称
     * @param config 连接配置
     * @return 最终数据库名
     */
    public String resolveDatabaseName(String schemaName, MetaSchemaConfigDto config) {
        return StringUtils.hasText(config.getDatabaseName()) ? config.getDatabaseName() : schemaName;
    }

    private void validateConfig(MetaSchemaConfigDto config) {
        // 1. 基础连接信息必须完整，否则无法建立目标数据源连接。
        if (config == null
                || !StringUtils.hasText(config.getHost())
                || config.getPort() == null
                || !StringUtils.hasText(config.getUsername())
                || !StringUtils.hasText(config.getPassword())) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_DATA_SOURCE_CONFIG, "数据源连接配置不完整");
        }
    }

    private void appendJdbcParams(StringBuilder builder,
                                  Map<String, Object> params,
                                  String prefix) {
        if (params == null || params.isEmpty()) {
            return;
        }

        for (Map.Entry<String, Object> entry : params.entrySet()) {
            builder.append(prefix)
                    .append(entry.getKey())
                    .append("=")
                    .append(entry.getValue());
        }
    }
}
