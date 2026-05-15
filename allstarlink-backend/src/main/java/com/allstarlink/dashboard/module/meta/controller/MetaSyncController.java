package com.allstarlink.dashboard.module.meta.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.meta.model.response.MetaSyncResponse;
import com.allstarlink.dashboard.module.meta.service.MetaSyncService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 元数据同步控制器。
 *
 * @author Melody
 */
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/meta/schemas")
public class MetaSyncController {

    private final MetaSyncService metaSyncService;

    /**
     * 手动触发指定元数据源同步。
     *
     * @param id 元数据源 ID
     * @return 同步结果
     */
    @PostMapping("/{id}/sync")
    public Result<MetaSyncResponse> sync(@PathVariable("id") Long id) {
        return Results.success(metaSyncService.syncSchema(id));
    }
}
