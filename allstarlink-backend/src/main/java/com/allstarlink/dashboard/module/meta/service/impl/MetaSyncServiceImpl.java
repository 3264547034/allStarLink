package com.allstarlink.dashboard.module.meta.service.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaSchemaMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaTableMapper;
import com.allstarlink.dashboard.module.meta.enums.DelFlagEnum;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import com.allstarlink.dashboard.module.meta.enums.MetaStatusEnum;
import com.allstarlink.dashboard.module.meta.enums.MetaSyncStatusEnum;
import com.allstarlink.dashboard.module.meta.model.dto.FieldMetaDto;
import com.allstarlink.dashboard.module.meta.model.dto.SchemaMetaSnapshotDto;
import com.allstarlink.dashboard.module.meta.model.dto.TableMetaDto;
import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.meta.model.response.MetaSyncResponse;
import com.allstarlink.dashboard.module.meta.service.MetaSyncService;
import com.allstarlink.dashboard.module.meta.support.MetaCollectorFactory;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 元数据同步服务实现。
 *
 * @author Melody
 */
@Service
@RequiredArgsConstructor
public class MetaSyncServiceImpl implements MetaSyncService {

    private final MetaSchemaMapper metaSchemaMapper;

    private final MetaTableMapper metaTableMapper;

    private final MetaFieldMapper metaFieldMapper;

    private final MetaCollectorFactory metaCollectorFactory;

    @Override
    public MetaSyncResponse syncSchema(Long schemaId) {
        // 1. 校验元数据源是否存在且类型受支持。
        MetaSchemaDO schema = metaSchemaMapper.selectById(schemaId);
        if (schema == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "Meta schema not found: id=" + schemaId);
        }
        EngineType engineType = parseEngineType(schema.getEngine());

        // 2. 先写入运行中状态，再执行全量同步。
        metaSchemaMapper.updateSyncStatus(schemaId, MetaSyncStatusEnum.RUNNING.name(), null);
        LocalDateTime syncTime = LocalDateTime.now();

        try {
            SchemaMetaSnapshotDto snapshot = metaCollectorFactory.getCollector(engineType).collect(schema);
            MetaSyncResponse response = buildBaseResponse(schema, syncTime);

            syncTables(schemaId, snapshot, syncTime, response);

            // 3. 同步成功后回写元数据源同步结果。
            metaSchemaMapper.updateSyncResult(
                    schemaId,
                    MetaSyncStatusEnum.SUCCESS.name(),
                    buildSuccessMessage(response),
                    syncTime);
            return response;
        } catch (RuntimeException exception) {
            // 4. 同步失败时回写失败状态，并继续抛出异常。
            metaSchemaMapper.updateSyncResult(
                    schemaId,
                    MetaSyncStatusEnum.FAILED.name(),
                    buildFailureMessage(exception),
                    syncTime);
            throw exception;
        }
    }

    /**
     * 同步表及字段结构。
     *
     * @param schemaId 元数据源 ID
     * @param snapshot 结构快照
     * @param syncTime 同步时间
     * @param response 同步结果
     */
    private void syncTables(Long schemaId,
                            SchemaMetaSnapshotDto snapshot,
                            LocalDateTime syncTime,
                            MetaSyncResponse response) {
        // 1. 先加载当前元数据源下已存在的表结构，便于后续做全量覆盖比对。
        Map<String, MetaTableDO> existingTableMap = buildTableMap(metaTableMapper.selectBySchemaId(schemaId));

        // 2. 逐表处理当前数据库中的真实结构，不存在则新增，存在则更新并恢复删除标记。
        for (TableMetaDto tableMeta : snapshot.getTables()) {
            MetaTableDO table = existingTableMap.remove(tableMeta.getTableName());
            if (table == null) {
                table = new MetaTableDO();
                table.setSchemaId(schemaId);
                table.setName(tableMeta.getTableName());
                table.setTableComment(tableMeta.getTableComment());
                table.setStorageSize(tableMeta.getStorageSize());
                table.setStatus(MetaStatusEnum.ENABLED.code());
                table.setSyncTime(syncTime);
                table.setIsDeleted(DelFlagEnum.NORMAL.code());
                metaTableMapper.insert(table);
                response.increaseTableInserted();
            } else {
                table.setTableComment(tableMeta.getTableComment());
                table.setStorageSize(tableMeta.getStorageSize());
                table.setSyncTime(syncTime);
                table.setIsDeleted(DelFlagEnum.NORMAL.code());
                metaTableMapper.updateSyncInfo(table);
                response.increaseTableUpdated();
            }

            syncFields(table, snapshot.getFieldsByTableName().get(table.getName()), syncTime, response);
        }

        // 3. 遍历未命中的历史表记录，将数据库中已不存在的表及其字段标记为删除。
        for (MetaTableDO staleTable : existingTableMap.values()) {
            if (metaTableMapper.markDeleted(staleTable.getId(), syncTime) > 0) {
                response.increaseTableDeleted();
            }
            response.increaseFieldDeleted(metaFieldMapper.markDeletedByTableId(staleTable.getId(), syncTime));
        }
    }

    /**
     * 同步指定表的字段结构。
     *
     * @param table 元数据表
     * @param fieldMetas 字段快照
     * @param syncTime 同步时间
     * @param response 同步结果
     */
    private void syncFields(MetaTableDO table,
                            List<FieldMetaDto> fieldMetas,
                            LocalDateTime syncTime,
                            MetaSyncResponse response) {
        // 1. 先加载当前表下已存在的字段结构，便于按字段名做全量覆盖同步。
        Map<String, MetaFieldDO> existingFieldMap = buildFieldMap(metaFieldMapper.selectByTableId(table.getId()));
        List<FieldMetaDto> currentFields = fieldMetas == null ? Collections.<FieldMetaDto>emptyList() : fieldMetas;

        // 2. 逐字段处理真实结构，不存在则新增，存在则更新并恢复删除标记。
        for (FieldMetaDto fieldMeta : currentFields) {
            MetaFieldDO field = existingFieldMap.remove(fieldMeta.getColumnName());
            if (field == null) {
                field = new MetaFieldDO();
                field.setTableId(table.getId());
                field.setTableName(table.getName());
                field.setName(fieldMeta.getColumnName());
                field.setDataType(fieldMeta.getDataType());
                field.setColumnComment(fieldMeta.getColumnComment());
                field.setStatus(MetaStatusEnum.ENABLED.code());
                field.setOrdinalPosition(fieldMeta.getOrdinalPosition());
                field.setIsNullable(fieldMeta.getIsNullable());
                field.setColumnKey(fieldMeta.getColumnKey());
                field.setSyncTime(syncTime);
                field.setIsDeleted(DelFlagEnum.NORMAL.code());
                metaFieldMapper.insert(field);
                response.increaseFieldInserted();
            } else {
                field.setTableName(table.getName());
                field.setDataType(fieldMeta.getDataType());
                field.setColumnComment(fieldMeta.getColumnComment());
                field.setOrdinalPosition(fieldMeta.getOrdinalPosition());
                field.setIsNullable(fieldMeta.getIsNullable());
                field.setColumnKey(fieldMeta.getColumnKey());
                field.setSyncTime(syncTime);
                field.setIsDeleted(DelFlagEnum.NORMAL.code());
                metaFieldMapper.updateSyncInfo(field);
                response.increaseFieldUpdated();
            }
        }

        // 3. 遍历未命中的历史字段记录，将数据库中已不存在的字段标记为删除。
        for (MetaFieldDO staleField : existingFieldMap.values()) {
            if (metaFieldMapper.markDeleted(staleField.getId(), syncTime) > 0) {
                response.increaseFieldDeleted();
            }
        }
    }

    /**
     * 构建同步结果基础对象。
     *
     * @param schema 元数据源
     * @param syncTime 同步时间
     * @return 同步结果
     */
    private MetaSyncResponse buildBaseResponse(MetaSchemaDO schema, LocalDateTime syncTime) {
        // 1. 初始化同步结果主体信息。
        MetaSyncResponse response = new MetaSyncResponse();
        response.setSchemaId(schema.getId());
        response.setSchemaName(schema.getName());

        // 2. 初始化各类统计计数，保持返回结构稳定。
        response.setTableInserted(0L);
        response.setTableUpdated(0L);
        response.setTableDeleted(0L);
        response.setFieldInserted(0L);
        response.setFieldUpdated(0L);
        response.setFieldDeleted(0L);

        // 3. 回填本次同步时间。
        response.setSyncTime(syncTime);
        return response;
    }

    /**
     * 构建表名到元数据表的映射。
     *
     * @param tables 元数据表列表
     * @return 映射结果
     */
    private Map<String, MetaTableDO> buildTableMap(List<MetaTableDO> tables) {
        // 1. 按表名构建映射，便于同步时 O(1) 命中已有记录。
        Map<String, MetaTableDO> tableMap = new LinkedHashMap<String, MetaTableDO>();

        // 2. 保持原有顺序写入映射，方便问题排查时观察处理顺序。
        for (MetaTableDO table : tables) {
            tableMap.put(table.getName(), table);
        }
        return tableMap;
    }

    /**
     * 构建字段名到元数据字段的映射。
     *
     * @param fields 元数据字段列表
     * @return 映射结果
     */
    private Map<String, MetaFieldDO> buildFieldMap(List<MetaFieldDO> fields) {
        // 1. 按字段名构建映射，便于同步时直接命中已有字段记录。
        Map<String, MetaFieldDO> fieldMap = new LinkedHashMap<String, MetaFieldDO>();

        // 2. 保持原有顺序写入映射，方便问题排查时观察处理顺序。
        for (MetaFieldDO field : fields) {
            fieldMap.put(field.getName(), field);
        }
        return fieldMap;
    }

    /**
     * 构建成功消息。
     *
     * @param response 同步结果
     * @return 成功消息
     */
    private String buildSuccessMessage(MetaSyncResponse response) {
        return String.format(
                "tables(inserted=%d,updated=%d,deleted=%d), fields(inserted=%d,updated=%d,deleted=%d)",
                response.getTableInserted(),
                response.getTableUpdated(),
                response.getTableDeleted(),
                response.getFieldInserted(),
                response.getFieldUpdated(),
                response.getFieldDeleted());
    }

    /**
     * 构建失败消息。
     *
     * @param exception 异常信息
     * @return 失败消息
     */
    private String buildFailureMessage(RuntimeException exception) {
        Throwable cause = exception.getCause();
        String message = cause != null && cause.getMessage() != null ? cause.getMessage() : exception.getMessage();
        return message == null ? exception.getClass().getSimpleName() : message;
    }

    private EngineType parseEngineType(String engine) {
        // 1. 引擎配置不能为空，否则无法路由到对应的元数据采集策略。
        if (engine == null) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "Unsupported meta schema engine: null");
        }

        // 2. 统一按大写枚举值解析，非法值走受控业务异常出口。
        try {
            return EngineType.valueOf(engine.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "Unsupported meta schema engine: " + engine);
        }
    }
}
