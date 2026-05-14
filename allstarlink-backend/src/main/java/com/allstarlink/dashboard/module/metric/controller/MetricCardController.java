package com.allstarlink.dashboard.module.metric.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardPageRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardSaveRequest;
import com.allstarlink.dashboard.module.metric.model.response.MetricCardDetailResponse;
import com.allstarlink.dashboard.module.metric.model.response.MetricCardListItemResponse;
import com.allstarlink.dashboard.module.metric.service.MetricCardService;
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
 * 指标卡控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/metric-cards")
public class MetricCardController {

    private final MetricCardService metricCardService;

    /**
     * 分页查询指标卡列表。
     *
     * @param request 查询条件
     * @return 指标卡分页结果
     */
    @GetMapping
    public Result<PageResponse<MetricCardListItemResponse>> list(@Valid MetricCardPageRequest request) {
        return Results.success(metricCardService.list(request));
    }

    /**
     * 创建指标卡。
     *
     * @param request 指标卡请求
     * @return 指标卡ID
     */
    @PostMapping
    public Result<Long> create(@Valid @RequestBody MetricCardSaveRequest request) {
        return Results.success(metricCardService.create(request));
    }

    /**
     * 更新指标卡。
     *
     * @param id 指标卡ID
     * @param request 指标卡请求
     * @return 更新结果
     */
    @PutMapping("/{id}")
    public Result<Boolean> update(@PathVariable("id") Long id, @Valid @RequestBody MetricCardSaveRequest request) {
        metricCardService.update(id, request);
        return Results.success(Boolean.TRUE);
    }

    /**
     * 查询指标卡详情。
     *
     * @param id 指标卡ID
     * @return 指标卡详情
     */
    @GetMapping("/{id}")
    public Result<MetricCardDetailResponse> detail(@PathVariable("id") Long id) {
        return Results.success(metricCardService.detail(id));
    }

    /**
     * 删除指标卡定义。
     *
     * @param id 指标卡ID
     * @return 删除结果
     */
    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable("id") Long id) {
        metricCardService.delete(id);
        return Results.success(Boolean.TRUE);
    }
}
