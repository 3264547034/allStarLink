package com.allstarlink.dashboard.module.meta.model.dto;

import lombok.Data;

import java.util.List;
import java.util.Map;

/**
 * 通用元数据结构快照对象。
 *
 * @author Melody
 */
@Data
public class SchemaMetaSnapshotDto {

    private List<TableMetaDto> tables;

    private Map<String, List<FieldMetaDto>> fieldsByTableName;
}
