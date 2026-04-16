package com.allstarlink.dashboard.domain.datasource.controller;

import com.allstarlink.dashboard.domain.datasource.model.response.DataSourceOverviewResponse;
import com.allstarlink.dashboard.domain.datasource.service.DataSourceService;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/datasources")
public class DataSourceController {

    private final DataSourceService dataSourceService;

    @GetMapping("/overview")
    public Result<List<DataSourceOverviewResponse>> overview() {
        return Results.success(dataSourceService.listOverview());
    }
}
