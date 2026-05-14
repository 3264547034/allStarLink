package com.allstarlink.dashboard.module.metric.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.metric.model.request.MetricPageRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricSaveRequest;
import com.allstarlink.dashboard.module.metric.model.response.MetricDetailResponse;
import com.allstarlink.dashboard.module.metric.model.response.MetricListItemResponse;
import com.allstarlink.dashboard.module.metric.service.MetricService;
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
 * 指标定义控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/metrics")
public class MetricController {

    private final MetricService metricService;

    /**
     * 分页查询指标列表。
     *
     * @param request 查询条件
     * @return 指标分页结果
     */
    @GetMapping
    public Result<PageResponse<MetricListItemResponse>> list(@Valid MetricPageRequest request) {
        return Results.success(metricService.list(request));
    }

    /**
     * 创建指标定义。
     *
     * @param request 指标定义请求
     * @return 指标ID
     */
    @PostMapping
    public Result<Long> create(@Valid @RequestBody MetricSaveRequest request) {
        return Results.success(metricService.create(request));
    }

    /**
     * 更新指标定义。
     *
     * @param id 指标ID
     * @param request 指标定义请求
     * @return 更新结果
     */
    @PutMapping("/{id}")
    public Result<Boolean> update(@PathVariable("id") Long id, @Valid @RequestBody MetricSaveRequest request) {
        metricService.update(id, request);
        return Results.success(Boolean.TRUE);
    }

    /**
     * 查询指标详情。
     *
     * @param id 指标ID
     * @return 指标详情
     */
    @GetMapping("/{id}")
    public Result<MetricDetailResponse> detail(@PathVariable("id") Long id) {
        return Results.success(metricService.detail(id));
    }

    /**
     * 删除指标定义。
     *
     * @param id 指标ID
     * @return 删除结果
     */
    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable("id") Long id) {
        metricService.delete(id);
        return Results.success(Boolean.TRUE);
    }
}
