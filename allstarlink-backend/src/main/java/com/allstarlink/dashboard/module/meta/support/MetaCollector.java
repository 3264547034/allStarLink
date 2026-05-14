package com.allstarlink.dashboard.module.meta.support;

import com.allstarlink.dashboard.module.meta.enums.EngineType;
import com.allstarlink.dashboard.module.meta.model.dto.SchemaMetaSnapshotDto;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;

/**
 * 元数据采集器接口。
 *
 * @author Melody
 */
public interface MetaCollector {

    /**
     * 返回当前采集器支持的数据源引擎类型。
     *
     * @return 数据源引擎类型
     */
    EngineType supportType();

    /**
     * 采集指定数据源的结构快照。
     *
     * @param schema 元数据源配置
     * @return 结构快照
     */
    SchemaMetaSnapshotDto collect(MetaSchemaDO schema);
}
