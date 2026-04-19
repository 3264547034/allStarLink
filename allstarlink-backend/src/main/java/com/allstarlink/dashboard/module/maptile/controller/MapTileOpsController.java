package com.allstarlink.dashboard.module.maptile.controller;

import com.allstarlink.dashboard.framework.convention.Result;
import com.allstarlink.dashboard.framework.web.Results;
import com.allstarlink.dashboard.module.maptile.service.MapTileBuildService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 地图切片运维接口。
 */
@RestController
@RequiredArgsConstructor
@RequestMapping("/v1/map-tiles/{source}")
public class MapTileOpsController {

    private final MapTileBuildService mapTileBuildService;

    /**
     * 手动触发指定批次的历史点切片任务。
     *
     * @param batchNo 小时级批次号，格式 yyyyMMddHH
     * @return 本次触发的批次信息
     */
    @PostMapping("/build-batch")
    public Result<Map<String, Object>> buildBatch(@PathVariable("source") String source,
                                                  @RequestParam("batchNo") String batchNo) {
        // 1. 先接收外部传入的 batchNo，便于手工补历史小时或重复生成指定批次。
        // 2. 再调用现有构建服务执行 GeoJSON 导出和 MBTiles 切片流程。
        // 3. 最后返回本次触发的批次号，方便前端或运维脚本确认实际执行目标。
        mapTileBuildService.buildBatch(source, batchNo);

        Map<String, Object> data = new LinkedHashMap<String, Object>();
        data.put("source", source.toUpperCase());
        data.put("batchNo", batchNo);
        data.put("triggered", Boolean.TRUE);
        return Results.success("已触发指定批次历史切片任务", data);
    }
}
