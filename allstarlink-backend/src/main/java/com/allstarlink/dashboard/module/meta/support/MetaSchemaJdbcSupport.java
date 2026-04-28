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
 * @author Codex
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
                .append(StringUtils.hasText(config.getDatabaseName()) ? config.getDatabaseName() : schemaName)
                .append("?useSSL=false")
                .append("&allowPublicKeyRetrieval=true")
                .append("&serverTimezone=UTC")
                .append("&characterEncoding=utf8");

        // 2. 再追加元数据源声明的扩展连接参数，兼容未来更细粒度的连接配置。
        if (config.getParams() != null) {
            for (Map.Entry<String, Object> entry : config.getParams().entrySet()) {
                builder.append("&")
                        .append(entry.getKey())
                        .append("=")
                        .append(entry.getValue());
            }
        }
        return builder.toString();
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
}
