package com.allstarlink.dashboard.module.meta.service;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldPageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldUpdateRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaFieldResponse;

/**
 * 元数据字段服务。
 *
 * @author Melody
 */
public interface MetaFieldService {

    PageResponse<MetaFieldResponse> list(MetaFieldPageRequest request);

    MetaFieldResponse detail(Long id);

    void update(Long id, MetaFieldUpdateRequest request);

    void delete(Long id);
}
