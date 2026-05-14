package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchItemResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.maptile.dao.mapper.Neo4jTopologyTaskMapper;
import com.allstarlink.dashboard.module.maptile.support.TilePathResolver;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.nio.file.Files;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * 历史地图批次状态服务。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class HistoryMapBatchStatusService {

    private static final int DEFAULT_RECENT_DAYS = 30;

    private static final DateTimeFormatter BATCH_FORMATTER = DateTimeFormatter.ofPattern("yyyyMMddHH");

    private static final DateTimeFormatter LABEL_FORMATTER = DateTimeFormatter.ofPattern("MM-dd HH:00");

    private static final String STATUS_NO_DATA = "NO_DATA";

    private static final String STATUS_BUILDABLE = "BUILDABLE";

    private static final String STATUS_GENERATED = "GENERATED";

    private final Neo4jTopologyTaskMapper neo4jTopologyTaskMapper;

    private final TilePathResolver tilePathResolver;

    /**
     * 查询近 30 天历史地图批次状态。
     *
     * @param source 数据源
     * @return 批次状态列表
     */
    public HistoryMapBatchListResponse listRecentBatchStatuses(MapSourceEnum source) {
        return buildRecentBatchStatuses(source);
    }

    private HistoryMapBatchListResponse buildRecentBatchStatuses(MapSourceEnum source) {
        // 1. 先把当前时间收敛到整点，作为近 30 天批次窗口的结束时间。
        // 2. 再从 neo4j_topology_task 表查询该窗口内构建成功的 batchNo 集合。
        // 3. 最后逐小时检查本地地图产物，合成前端控件需要的状态列表。
        LocalDateTime endHour = LocalDateTime.now().withMinute(0).withSecond(0).withNano(0);
        LocalDateTime startHour = endHour.minusDays(DEFAULT_RECENT_DAYS).plusHours(1);
        List<LocalDateTime> hours = buildHours(startHour, endHour);

        String taskName = resolveTaskName(source);
        List<String> successBatchNos = neo4jTopologyTaskMapper.selectSuccessBatchNos(
                source.getCode(),
                taskName,
                Long.valueOf(startHour.format(BATCH_FORMATTER)),
                Long.valueOf(endHour.format(BATCH_FORMATTER))
        );
        Set<String> successBatchSet = new HashSet<String>(successBatchNos);

        List<HistoryMapBatchItemResponse> items = new ArrayList<HistoryMapBatchItemResponse>(hours.size());
        for (LocalDateTime hour : hours) {
            String batchNo = hour.format(BATCH_FORMATTER);
            boolean hasSuccessRecord = successBatchSet.contains(batchNo);
            boolean hasLocalTile = hasSuccessRecord && hasLocalTileData(source, batchNo);
            items.add(buildBatchItem(batchNo, hour, hasSuccessRecord, hasLocalTile));
        }

        HistoryMapBatchListResponse response = new HistoryMapBatchListResponse();
        response.setSource(source.getDisplayName());
        response.setDate(endHour.toLocalDate().toString());
        response.setDays(DEFAULT_RECENT_DAYS);
        response.setBatches(items);
        return response;
    }

    /**
     * 根据数据源解析对应的 neo4j_topology_task 任务名。
     */
    private static String resolveTaskName(MapSourceEnum source) {
        switch (source) {
            case ALLSTARLINK:
                return "node_topology";
            case AREDN:
                return "online_snapshot";
            case BRANDMEISTER:
                return "graph_sync_talkgroup";
            default:
                throw new IllegalArgumentException("Unsupported source: " + source);
        }
    }

    private List<LocalDateTime> buildHours(LocalDateTime startHour, LocalDateTime endHour) {
        // 1. 从最新小时倒序生成时间轴，保证前端默认优先看到最近批次。
        // 2. 一直回退到近 7 天窗口起点，形成完整的小时粒度列表。
        // 3. 后续即使某小时无数据，也会返回禁用状态，便于前端完整展示月-日-小时控件。
        List<LocalDateTime> results = new ArrayList<LocalDateTime>();
        LocalDateTime current = endHour;
        while (!current.isBefore(startHour)) {
            results.add(current);
            current = current.minusHours(1);
        }
        return results;
    }

    private HistoryMapBatchItemResponse buildBatchItem(String batchNo,
                                                       LocalDateTime hour,
                                                       boolean hasNeo4jData,
                                                       boolean hasLocalTile) {
        // 1. 先填充批次基础字段和数据来源标记，保持接口字段稳定。
        // 2. 如果 neo4j_topology_task 中无 SUCCESS 记录，则标记为无数据并禁用选择。
        // 3. 如果有 SUCCESS 记录，再根据本地地图文件是否完整区分已生成和可生成。
        HistoryMapBatchItemResponse item = new HistoryMapBatchItemResponse();
        item.setBatchNo(batchNo);
        item.setLabel(hour.format(LABEL_FORMATTER));
        item.setHasNeo4jData(hasNeo4jData);
        item.setHasLocalTile(hasLocalTile);
        item.setHasPoints(hasNeo4jData);
        item.setHasEdges(hasNeo4jData);

        if (!hasNeo4jData) {
            item.setStatus(STATUS_NO_DATA);
            item.setStatusText("无数据");
            item.setSelectable(Boolean.FALSE);
            return item;
        }

        if (hasLocalTile) {
            item.setStatus(STATUS_GENERATED);
            item.setStatusText("已生成");
        } else {
            item.setStatus(STATUS_BUILDABLE);
            item.setStatusText("可生成");
        }
        item.setSelectable(Boolean.TRUE);
        return item;
    }

    private boolean hasLocalTileData(MapSourceEnum source, String batchNo) {
        // 1. 先检查 GeoJSON 点文件，确认该批次点位导出已经完成。
        // 2. 再检查边缓存和邻接缓存，保证地图拓扑查询可以直接读取本地文件。
        // 3. 当前按用户要求只检查本地文件，不访问远程 TileServer 或 Linux 文件系统。
        return Files.isRegularFile(tilePathResolver.resolveGeoJsonPath(source, batchNo))
                && Files.isRegularFile(tilePathResolver.resolveTopologyEdgesPath(source, batchNo))
                && Files.isRegularFile(tilePathResolver.resolveTopologyAdjacencyPath(source, batchNo));
    }

}
