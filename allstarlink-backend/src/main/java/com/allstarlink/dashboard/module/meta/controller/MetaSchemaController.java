package com.allstarlink.dashboard.module.meta.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaSchemaResponse;
import com.allstarlink.dashboard.module.meta.service.MetaSchemaService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

/**
 * 元数据源控制器。
 *
 * @author Codex
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/meta/schemas")
public class MetaSchemaController {

    private final MetaSchemaService metaSchemaService;

    @GetMapping
    public Result<PageResponse<MetaSchemaResponse>> list(@Valid MetaSchemaPageRequest request) {
        // 1. 先接收分页与筛选条件，保持元数据源列表接口与其他元数据模块的分页风格一致。
        // 2. 再委托 service 执行查询，并统一包装为 Result 返回给前端下拉或列表页面复用。
        return Results.success(metaSchemaService.list(request));
    }

    @GetMapping("/{id}")
    public Result<MetaSchemaResponse> detail(@PathVariable("id") Long id) {
        // 1. 先按主键查询元数据源详情，供指标配置页回显或后续扩展场景复用。
        // 2. 再将查询结果包装为统一响应体返回，保持控制层输出协议一致。
        return Results.success(metaSchemaService.detail(id));
    }
}
