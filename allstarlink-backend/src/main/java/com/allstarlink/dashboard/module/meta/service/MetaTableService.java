package com.allstarlink.dashboard.module.meta.service;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.module.meta.model.request.MetaTablePageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaTableUpdateRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaTableResponse;

/**
 * 元数据表服务。
 *
 * @author Melody
 */
public interface MetaTableService {

    PageResponse<MetaTableResponse> list(MetaTablePageRequest request);

    MetaTableResponse detail(Long id);

    void update(Long id, MetaTableUpdateRequest request);

    void delete(Long id);
}
