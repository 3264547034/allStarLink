package com.allstarlink.dashboard.module.meta.support;

import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import com.allstarlink.dashboard.module.meta.model.dto.MysqlFieldMetaDto;
import com.allstarlink.dashboard.module.meta.model.dto.MysqlSchemaSnapshotDto;
import com.allstarlink.dashboard.module.meta.model.dto.MysqlTableMetaDto;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * MySQL 元数据采集器。
 *
 * @author Codex
 */
@Component
@RequiredArgsConstructor
public class MysqlMetaCollector {

    private static final String TABLE_SQL = "select table_name, table_comment, data_length + index_length as storage_size "
            + "from information_schema.tables where table_schema = ? order by table_name asc";

    private static final String FIELD_SQL = "select table_name, column_name, data_type, column_comment, ordinal_position, "
            + "is_nullable, column_key from information_schema.columns where table_schema = ? "
            + "order by table_name asc, ordinal_position asc";

    private final ObjectMapper objectMapper;

    /**
     * 采集指定元数据源的结构快照。
     *
     * @param schema 元数据源
     * @return 结构快照
     */
    public MysqlSchemaSnapshotDto collect(MetaSchemaDO schema) {
        // 1. 先解析外部数据源连接配置，准备后续 JDBC 采集参数。
        MetaSchemaConfigDto config = parseConfig(schema.getConf());
        List<MysqlTableMetaDto> tables = new ArrayList<MysqlTableMetaDto>();
        Map<String, List<MysqlFieldMetaDto>> fieldsByTableName = new LinkedHashMap<String, List<MysqlFieldMetaDto>>();

        // 2. 建立目标 MySQL 连接，并分别采集表结构和字段结构。
        try (Connection connection = DriverManager.getConnection(buildJdbcUrl(schema.getName(), config),
                config.getUsername(), config.getPassword())) {
            collectTables(connection, schema.getName(), tables);
            collectFields(connection, schema.getName(), fieldsByTableName);
        } catch (SQLException exception) {
            throw new IllegalStateException("Failed to collect mysql metadata", exception);
        }

        // 3. 组装本次采集得到的结构快照，返回给同步服务统一处理。
        MysqlSchemaSnapshotDto snapshot = new MysqlSchemaSnapshotDto();
        snapshot.setTables(tables);
        snapshot.setFieldsByTableName(fieldsByTableName);
        return snapshot;
    }

    /**
     * 解析元数据源连接配置。
     *
     * @param conf 配置 JSON
     * @return 连接配置对象
     */
    private MetaSchemaConfigDto parseConfig(String conf) {
        try {
            return objectMapper.readValue(conf, MetaSchemaConfigDto.class);
        } catch (Exception exception) {
            throw new IllegalStateException("Failed to parse meta schema config", exception);
        }
    }

    /**
     * 构建 JDBC 连接地址。
     *
     * @param schemaName 目标库名
     * @param config 连接配置
     * @return JDBC 地址
     */
    private String buildJdbcUrl(String schemaName, MetaSchemaConfigDto config) {
        // 1. 先拼接项目统一使用的基础连接参数。
        StringBuilder builder = new StringBuilder("jdbc:mysql://")
                .append(config.getHost())
                .append(":")
                .append(config.getPort())
                .append("/")
                .append(schemaName)
                .append("?useSSL=false")
                .append("&allowPublicKeyRetrieval=true")
                .append("&serverTimezone=UTC")
                .append("&characterEncoding=utf8");

        // 2. 再追加元数据源里声明的扩展连接参数。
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

    /**
     * 查询全部表元数据。
     *
     * @param connection 数据库连接
     * @param schemaName 目标库名
     * @param tables 表结果集
     * @throws SQLException SQL 异常
     */
    private void collectTables(Connection connection,
                               String schemaName,
                               List<MysqlTableMetaDto> tables) throws SQLException {
        // 1. 按目标库名查询 information_schema.tables。
        try (PreparedStatement statement = connection.prepareStatement(TABLE_SQL)) {
            statement.setString(1, schemaName);

            // 2. 逐行转换为表元数据对象，供同步服务做全量比对。
            try (ResultSet resultSet = statement.executeQuery()) {
                while (resultSet.next()) {
                    MysqlTableMetaDto table = new MysqlTableMetaDto();
                    table.setTableName(resultSet.getString("table_name"));
                    table.setTableComment(resultSet.getString("table_comment"));
                    table.setStorageSize(getNullableLong(resultSet, "storage_size"));
                    tables.add(table);
                }
            }
        }
    }

    /**
     * 查询全部字段元数据。
     *
     * @param connection 数据库连接
     * @param schemaName 目标库名
     * @param fieldsByTableName 字段结果集
     * @throws SQLException SQL 异常
     */
    private void collectFields(Connection connection,
                               String schemaName,
                               Map<String, List<MysqlFieldMetaDto>> fieldsByTableName) throws SQLException {
        // 1. 按目标库名查询 information_schema.columns。
        try (PreparedStatement statement = connection.prepareStatement(FIELD_SQL)) {
            statement.setString(1, schemaName);

            // 2. 逐行转换为字段元数据对象，并按表名归集。
            try (ResultSet resultSet = statement.executeQuery()) {
                while (resultSet.next()) {
                    MysqlFieldMetaDto field = new MysqlFieldMetaDto();
                    field.setTableName(resultSet.getString("table_name"));
                    field.setColumnName(resultSet.getString("column_name"));
                    field.setDataType(toUpperCase(resultSet.getString("data_type")));
                    field.setColumnComment(resultSet.getString("column_comment"));
                    field.setOrdinalPosition(getNullableInteger(resultSet, "ordinal_position"));
                    field.setIsNullable("YES".equalsIgnoreCase(resultSet.getString("is_nullable")) ? 1 : 0);
                    field.setColumnKey(resultSet.getString("column_key"));
                    fieldsByTableName.computeIfAbsent(field.getTableName(), key -> new ArrayList<MysqlFieldMetaDto>())
                            .add(field);
                }
            }
        }
    }

    /**
     * 读取可空整数字段。
     *
     * @param resultSet 结果集
     * @param columnName 列名
     * @return 整数值
     * @throws SQLException SQL 异常
     */
    private Integer getNullableInteger(ResultSet resultSet, String columnName) throws SQLException {
        int value = resultSet.getInt(columnName);
        return resultSet.wasNull() ? null : value;
    }

    /**
     * 读取可空长整数字段。
     *
     * @param resultSet 结果集
     * @param columnName 列名
     * @return 长整数值
     * @throws SQLException SQL 异常
     */
    private Long getNullableLong(ResultSet resultSet, String columnName) throws SQLException {
        long value = resultSet.getLong(columnName);
        return resultSet.wasNull() ? null : value;
    }

    /**
     * 转换为大写字符串。
     *
     * @param value 原始值
     * @return 大写结果
     */
    private String toUpperCase(String value) {
        return value == null ? null : value.toUpperCase();
    }
}
