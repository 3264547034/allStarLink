package com.allstarlink.dashboard.module.maptile.job;

import com.allstarlink.dashboard.module.maptile.service.MapTileBuildService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * 地图切片定时任务。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class MapTileScheduleJob {

    private final MapTileBuildService mapTileBuildService;

    /**
     * 每小时第 10 分钟触发一次。
     */
    @Scheduled(cron = "0 10 * * * *")
    public void buildPreviousHourAllStarLinkTiles() {
//        log.info("map-tile: 开始触发上一小时 AllStarLink 历史点切片任务");
//        mapTileBuildService.buildPreviousHourAllStarLinkTiles();
    }
}
