package com.allstarlink.dashboard.domain.map.controller;

import com.allstarlink.dashboard.domain.map.model.request.MapBoundsRequest;
import com.allstarlink.dashboard.domain.map.model.response.MapBoundsResponse;
import com.allstarlink.dashboard.domain.map.service.MapService;
import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;

@Validated
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/map")
public class MapController {

    private final MapService mapService;

    @GetMapping("/bounds")
    public Result<MapBoundsResponse> bounds(@Valid MapBoundsRequest request) {
        return Results.success(mapService.queryBounds(request));
    }
}
