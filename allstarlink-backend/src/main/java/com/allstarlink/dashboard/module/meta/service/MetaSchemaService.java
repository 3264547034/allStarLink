package com.allstarlink.dashboard.module.meta.service;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaSchemaResponse;

/**
 * 元数据源服务。
 *
 * @author Codex
 */
public interface MetaSchemaService {

    PageResponse<MetaSchemaResponse> list(MetaSchemaPageRequest request);

    MetaSchemaResponse detail(Long id);
}
