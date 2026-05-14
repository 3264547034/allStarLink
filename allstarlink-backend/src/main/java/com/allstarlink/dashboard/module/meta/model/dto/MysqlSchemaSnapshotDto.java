package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

import java.util.List;
import java.util.Map;

/**
 * MySQL 元数据快照对象。
 *
 * @author Melody
 */
@Data
public class MysqlSchemaSnapshotDto {

    private List<MysqlTableMetaDto> tables;
    private Map<String, List<MysqlFieldMetaDto>> fieldsByTableName;
}
