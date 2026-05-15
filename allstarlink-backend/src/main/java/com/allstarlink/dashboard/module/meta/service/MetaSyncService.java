package com.allstarlink.dashboard.module.meta.service;

import com.allstarlink.dashboard.module.meta.model.response.MetaSyncResponse;

/**
 * 元数据同步服务。
 *
 * @author Melody
 */
public interface MetaSyncService {

    /**
     * 手动同步指定元数据源。
     *
     * @param schemaId 元数据源 ID
     * @return 同步结果
     */
    MetaSyncResponse syncSchema(Long schemaId);
}
