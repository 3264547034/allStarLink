package com.allstarlink.dashboard.domain.stats.controller;

import com.allstarlink.dashboard.domain.stats.model.response.StatsOverviewResponse;
import com.allstarlink.dashboard.domain.stats.service.StatsService;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/stats")
public class StatsController {

    private final StatsService statsService;

    @GetMapping("/overview")
    public Result<StatsOverviewResponse> overview() {
        return Results.success(statsService.overview());
    }
}
