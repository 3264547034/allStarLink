package com.allstarlink.dashboard.module.meta.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.meta.model.request.MetaTablePageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaTableUpdateRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaTableResponse;
import com.allstarlink.dashboard.module.meta.service.MetaTableService;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

/**
 * 元数据表控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/meta/tables")
public class MetaTableController {

    private final MetaTableService metaTableService;

    /**
     * 分页查询元数据表。
     *
     * @param request 查询条件
     * @return 分页结果
     */
    @GetMapping
    public Result<PageResponse<MetaTableResponse>> list(@Valid MetaTablePageRequest request) {
        return Results.success(metaTableService.list(request));
    }

    /**
     * 查询元数据表详情。
     *
     * @param id 表ID
     * @return 表详情
     */
    @GetMapping("/{id}")
    public Result<MetaTableResponse> detail(@PathVariable("id") Long id) {
        return Results.success(metaTableService.detail(id));
    }

    /**
     * 更新元数据表允许维护的信息。
     *
     * @param id 表ID
     * @param request 更新请求
     * @return 更新结果
     */
    @PutMapping("/{id}")
    public Result<Boolean> update(@PathVariable("id") Long id, @RequestBody MetaTableUpdateRequest request) {
        metaTableService.update(id, request);
        return Results.success(Boolean.TRUE);
    }

    /**
     * 删除元数据表。
     *
     * @param id 表ID
     * @return 删除结果
     */
    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable("id") Long id) {
        metaTableService.delete(id);
        return Results.success(Boolean.TRUE);
    }
}
