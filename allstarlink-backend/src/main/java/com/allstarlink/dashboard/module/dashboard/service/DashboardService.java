package com.allstarlink.dashboard.module.dashboard.service;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardPageRequest;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardSaveRequest;
import com.allstarlink.dashboard.module.dashboard.model.response.DashboardDetailResponse;
import com.allstarlink.dashboard.module.dashboard.model.response.DashboardListItemResponse;

/**
 * 指标看板服务接口。
 *
 * @author Melody
 */
public interface DashboardService {

    /**
     * 分页查询看板列表。
     *
     * @param request 查询条件
     * @return 看板分页结果
     */
    PageResponse<DashboardListItemResponse> list(DashboardPageRequest request);

    /**
     * 创建看板。
     *
     * @param request 看板保存请求
     * @return 看板 ID
     */
    Long create(DashboardSaveRequest request);

    /**
     * 更新看板。
     *
     * @param id 看板 ID
     * @param request 看板保存请求
     */
    void update(Integer id, DashboardSaveRequest request);

    /**
     * 查询看板详情。
     *
     * @param id 看板 ID
     * @return 看板详情
     */
    DashboardDetailResponse detail(Integer id);

    /**
     * 删除看板。
     *
     * @param id 看板 ID
     */
    void delete(Integer id);

    /**
     * 获取默认看板。
     * 优先返回 default_flag=1 的看板，其次返回最近更新的看板，无看板则返回 null。
     *
     * @return 默认看板，无看板时返回 null
     */
    DashboardDetailResponse getDefault();
}