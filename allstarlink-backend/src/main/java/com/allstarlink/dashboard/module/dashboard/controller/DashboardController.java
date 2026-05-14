package com.allstarlink.dashboard.module.dashboard.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardPageRequest;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardSaveRequest;
import com.allstarlink.dashboard.module.dashboard.model.response.DashboardDetailResponse;
import com.allstarlink.dashboard.module.dashboard.model.response.DashboardListItemResponse;
import com.allstarlink.dashboard.module.dashboard.service.DashboardService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

/**
 * 指标看板控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/dashboards")
public class DashboardController {

    private final DashboardService dashboardService;

    /**
     * 分页查询看板列表。
     *
     * @param request 查询条件
     * @return 看板分页结果
     */
    @GetMapping
    public Result<PageResponse<DashboardListItemResponse>> list(@Valid DashboardPageRequest request) {
        return Results.success(dashboardService.list(request));
    }

    /**
     * 创建看板。
     *
     * @param request 看板保存请求
     * @return 看板 ID
     */
    @PostMapping
    public Result<Long> create(@Valid @RequestBody DashboardSaveRequest request) {
        return Results.success(dashboardService.create(request));
    }

    /**
     * 更新看板。
     *
     * @param id 看板 ID
     * @param request 看板保存请求
     * @return 更新结果
     */
    @PutMapping("/{id}")
    public Result<Boolean> update(@PathVariable("id") Integer id,
                                   @Valid @RequestBody DashboardSaveRequest request) {
        dashboardService.update(id, request);
        return Results.success(Boolean.TRUE);
    }

    /**
     * 查询看板详情。
     *
     * @param id 看板 ID
     * @return 看板详情
     */
    @GetMapping("/{id}")
    public Result<DashboardDetailResponse> detail(@PathVariable("id") Integer id) {
        return Results.success(dashboardService.detail(id));
    }

    /**
     * 删除看板。
     *
     * @param id 看板 ID
     * @return 删除结果
     */
    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable("id") Integer id) {
        dashboardService.delete(id);
        return Results.success(Boolean.TRUE);
    }

    /**
     * 获取默认看板。
     *
     * @return 默认看板，无看板时返回 null
     */
    @GetMapping("/default")
    public Result<DashboardDetailResponse> getDefault() {
        return Results.success(dashboardService.getDefault());
    }
}