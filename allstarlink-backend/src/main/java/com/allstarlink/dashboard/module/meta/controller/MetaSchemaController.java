package com.allstarlink.dashboard.module.meta.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaSaveRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaSchemaResponse;
import com.allstarlink.dashboard.module.meta.service.MetaSchemaService;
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
 * 元数据源控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/meta/schemas")
public class MetaSchemaController {

    private final MetaSchemaService metaSchemaService;

    @GetMapping
    public Result<PageResponse<MetaSchemaResponse>> list(@Valid MetaSchemaPageRequest request) {
        // 1. 先接收分页与筛选条件，保持数据源列表接口与其他模块分页风格一致。
        // 2. 再委托 service 执行查询，并统一包装结果返回给前端页面复用。
        return Results.success(metaSchemaService.list(request));
    }

    @GetMapping("/{id}")
    public Result<MetaSchemaResponse> detail(@PathVariable("id") Long id) {
        // 1. 先按主键查询元数据源详情，供编辑弹窗或详情场景复用。
        // 2. 再将查询结果包装为统一响应体，保持控制层输出协议一致。
        return Results.success(metaSchemaService.detail(id));
    }

    @PostMapping
    public Result<Long> create(@Valid @RequestBody MetaSchemaSaveRequest request) {
        // 1. 先接收新增请求并完成基础字段校验，避免无效配置写入主库。
        // 2. 再委托 service 落库并返回主键，便于前端刷新列表或继续编辑。
        return Results.success(metaSchemaService.create(request));
    }

    @PutMapping("/{id}")
    public Result<Boolean> update(@PathVariable("id") Long id, @Valid @RequestBody MetaSchemaSaveRequest request) {
        // 1. 先按主键接收更新请求，统一由路径参数传递目标记录。
        // 2. 再执行受控更新并返回布尔结果，保持接口风格与其他模块一致。
        metaSchemaService.update(id, request);
        return Results.success(Boolean.TRUE);
    }

    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable("id") Long id) {
        // 1. 先接收删除请求并交给 service 做引用校验与兼容清理。
        // 2. 再返回布尔值，便于前端按统一删除流程处理反馈。
        metaSchemaService.delete(id);
        return Results.success(Boolean.TRUE);
    }
}
