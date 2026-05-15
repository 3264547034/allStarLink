package com.allstarlink.dashboard.module.meta.support;

import com.allstarlink.dashboard.module.meta.enums.EngineType;
import com.allstarlink.dashboard.module.meta.model.dto.FieldMetaDto;
import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import com.allstarlink.dashboard.module.meta.model.dto.SchemaMetaSnapshotDto;
import com.allstarlink.dashboard.module.meta.model.dto.TableMetaDto;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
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
 * ClickHouse 元数据采集器。
 *
 * @author Melody
 */
@Component
@RequiredArgsConstructor
public class ClickHouseMetaCollector implements MetaCollector {

    private static final String TABLE_SQL = "select name as table_name, comment as table_comment, total_bytes as storage_size "
            + "from system.tables where database = ? order by name asc";

    private static final String FIELD_SQL = "select table as table_name, name as column_name, type as data_type, "
            + "comment as column_comment, position as ordinal_position, "
            + "if(positionCaseInsensitive(type, 'Nullable(') = 1, 1, 0) as is_nullable, "
            + "if(is_in_primary_key = 1, 'PRI', '') as column_key "
            + "from system.columns where database = ? order by table asc, position asc";

    private final MetaSchemaJdbcSupport metaSchemaJdbcSupport;

    /**
     * 返回当前采集器支持的数据源引擎类型。
     *
     * @return 数据源引擎类型
     */
    @Override
    public EngineType supportType() {
        return EngineType.CLICKHOUSE;
    }

    /**
     * 采集指定 ClickHouse 数据源的结构快照。
     *
     * @param schema 元数据源
     * @return 结构快照
     */
    @Override
    public SchemaMetaSnapshotDto collect(MetaSchemaDO schema) {
        // 1. 先解析 ClickHouse 连接配置，并准备通用快照容器。
        MetaSchemaConfigDto config = metaSchemaJdbcSupport.parseConfig(schema.getConf());
        String databaseName = metaSchemaJdbcSupport.resolveDatabaseName(schema.getName(), config);
        List<TableMetaDto> tables = new ArrayList<TableMetaDto>();
        Map<String, List<FieldMetaDto>> fieldsByTableName = new LinkedHashMap<String, List<FieldMetaDto>>();

        // 2. 建立目标 ClickHouse 连接，并分别从 system.tables / system.columns 采集表和字段信息。
        try (Connection connection = DriverManager.getConnection(
                metaSchemaJdbcSupport.buildClickHouseJdbcUrl(schema.getName(), config),
                config.getUsername(),
                config.getPassword())) {
            collectTables(connection, databaseName, tables);
            collectFields(connection, databaseName, fieldsByTableName);
        } catch (SQLException exception) {
            throw new IllegalStateException("Failed to collect clickhouse metadata", exception);
        }

        // 3. 组装本次采集得到的结构快照，统一返回给同步服务做全量比对。
        SchemaMetaSnapshotDto snapshot = new SchemaMetaSnapshotDto();
        snapshot.setTables(tables);
        snapshot.setFieldsByTableName(fieldsByTableName);
        return snapshot;
    }

    /**
     * 查询指定库下的全部表元数据。
     *
     * @param connection 数据库连接
     * @param databaseName 目标库名
     * @param tables 表结果集
     * @throws SQLException SQL 异常
     */
    private void collectTables(Connection connection,
                               String databaseName,
                               List<TableMetaDto> tables) throws SQLException {
        // 1. 按目标库名查询 system.tables，获取表名、注释和存储大小等基础信息。
        try (PreparedStatement statement = connection.prepareStatement(TABLE_SQL)) {
            statement.setString(1, databaseName);

            // 2. 逐行转换为统一的表元数据对象，供同步服务做增量比对。
            try (ResultSet resultSet = statement.executeQuery()) {
                while (resultSet.next()) {
                    TableMetaDto table = new TableMetaDto();
                    table.setTableName(resultSet.getString("table_name"));
                    table.setTableComment(resultSet.getString("table_comment"));
                    table.setStorageSize(getNullableLong(resultSet, "storage_size"));
                    tables.add(table);
                }
            }
        }
    }

    /**
     * 查询指定库下的全部字段元数据。
     *
     * @param connection 数据库连接
     * @param databaseName 目标库名
     * @param fieldsByTableName 字段结果集
     * @throws SQLException SQL 异常
     */
    private void collectFields(Connection connection,
                               String databaseName,
                               Map<String, List<FieldMetaDto>> fieldsByTableName) throws SQLException {
        // 1. 按目标库名查询 system.columns，统一提取字段类型、顺序、可空性和主键标记。
        try (PreparedStatement statement = connection.prepareStatement(FIELD_SQL)) {
            statement.setString(1, databaseName);

            // 2. 逐行转换为统一的字段元数据对象，并按表名归集。
            try (ResultSet resultSet = statement.executeQuery()) {
                while (resultSet.next()) {
                    FieldMetaDto field = new FieldMetaDto();
                    field.setTableName(resultSet.getString("table_name"));
                    field.setColumnName(resultSet.getString("column_name"));
                    field.setDataType(resultSet.getString("data_type"));
                    field.setColumnComment(resultSet.getString("column_comment"));
                    field.setOrdinalPosition(getNullableInteger(resultSet, "ordinal_position"));
                    field.setIsNullable(getNullableInteger(resultSet, "is_nullable"));
                    field.setColumnKey(resultSet.getString("column_key"));
                    fieldsByTableName.computeIfAbsent(field.getTableName(), key -> new ArrayList<FieldMetaDto>())
                            .add(field);
                }
            }
        }
    }

    /**
     * 读取可空整数数字段。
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
}
