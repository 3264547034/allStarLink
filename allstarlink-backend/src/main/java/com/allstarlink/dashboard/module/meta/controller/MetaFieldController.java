package com.allstarlink.dashboard.module.meta.controller;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldPageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldUpdateRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaFieldResponse;
import com.allstarlink.dashboard.module.meta.service.MetaFieldService;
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
 * 元数据字段控制器。
 *
 * @author Melody
 */
@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/meta/fields")
public class MetaFieldController {

    private final MetaFieldService metaFieldService;

    /**
     * 分页查询元数据字段。
     *
     * @param request 查询条件
     * @return 分页结果
     */
    @GetMapping
    public Result<PageResponse<MetaFieldResponse>> list(@Valid MetaFieldPageRequest request) {
        return Results.success(metaFieldService.list(request));
    }

    /**
     * 查询元数据字段详情。
     *
     * @param id 字段ID
     * @return 字段详情
     */
    @GetMapping("/{id}")
    public Result<MetaFieldResponse> detail(@PathVariable("id") Long id) {
        return Results.success(metaFieldService.detail(id));
    }

    /**
     * 更新元数据字段允许维护的信息。
     *
     * @param id 字段ID
     * @param request 更新请求
     * @return 更新结果
     */
    @PutMapping("/{id}")
    public Result<Boolean> update(@PathVariable("id") Long id, @RequestBody MetaFieldUpdateRequest request) {
        metaFieldService.update(id, request);
        return Results.success(Boolean.TRUE);
    }

    /**
     * 删除元数据字段。
     *
     * @param id 字段ID
     * @return 删除结果
     */
    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable("id") Long id) {
        metaFieldService.delete(id);
        return Results.success(Boolean.TRUE);
    }
}
