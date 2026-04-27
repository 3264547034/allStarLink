package com.allstarlink.dashboard.module.map.dao.repository.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.neo4j.driver.Driver;
import org.neo4j.driver.Record;
import org.neo4j.driver.Session;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * BrandMeister 历史地图图查询策略。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class BrandMeisterHistoryMapGraphQueryStrategy extends AbstractHistoryMapGraphQueryStrategy {

    private static final DateTimeFormatter BATCH_FORMATTER = DateTimeFormatter.ofPattern("yyyyMMddHH");

    private static final String DEVICE_PREFIX = "device:";

    private static final String TG_PREFIX = "tg:";

    @Autowired(required = false)
    private Driver neo4jDriver;

    @Override
    public MapSourceEnum getSource() {
        return MapSourceEnum.BRANDMEISTER;
    }

    @Override
    public List<String> listAvailableBatchNos(String startBatchNo, String endBatchNo) {
        // 1. 先在 Java 侧展开近 7 天小时窗，避免 Cypher 中做复杂时间格式化。
        // 2. 再用单条 UNWIND 查询批量判断每个小时窗内是否存在有效时态关系。
        // 3. 最后只返回有有效 device->tg 关系的小时批次，供前端判断可生成状态。
        List<Map<String, Object>> batches = buildBatchWindows(startBatchNo, endBatchNo);
        String cypher =
                "UNWIND $batches AS batch " +
                        "MATCH (:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(:bm_talkgroup) " +
                        "WHERE r.start_time < batch.batchEnd " +
                        "  AND (r.end_time IS NULL OR r.end_time >= batch.batchStart) " +
                        "RETURN DISTINCT batch.batchNo AS batchNo " +
                        "ORDER BY batchNo ASC";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("batches", batches);
        log.info("history-map neo4j query, source={}, operation=listAvailableBatchNos, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameter("batches", batches)).list();
            List<String> results = new ArrayList<String>(records.size());
            for (Record record : records) {
                results.add(asString(record, "batchNo"));
            }
            return results;
        }
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listEdgesByNode(String batchNo, String nodeId, int limit) {
        // 1. 先把小时批次号解析成查询时间窗，统一 BrandMeister 时态边的命中口径。
        // 2. 再把前端传入的复合 nodeId 解析成 TG 或设备节点选择器。
        // 3. 最后只查询当前节点一跳内的 device->tg 关系，供缓存导出或降级查询复用。
        BatchTimeRange batchTimeRange = resolveBatchTimeRange(batchNo);
        NodeSelector nodeSelector = parseNodeSelector(nodeId);
        String cypher = buildEdgesByNodeCypher(nodeSelector);

        Map<String, Object> params = createBatchRangeParams(batchTimeRange);
        params.put("nodeId", nodeSelector.getRawId());
        params.put("deviceType", nodeSelector.getDeviceType());
        params.put("limit", limit);
        log.info("history-map neo4j query, source={}, operation=listEdgesByNode, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchStart", batchTimeRange.getBatchStart(),
                    "batchEnd", batchTimeRange.getBatchEnd(),
                    "nodeId", nodeSelector.getRawId(),
                    "deviceType", nodeSelector.getDeviceType(),
                    "limit", limit
            )).list();
            return convertEdgeRecords(records);
        }
    }

    @Override
    public List<HistoryMapGraphNodeDO> listNodesByNode(String batchNo, String nodeId, int limit) {
        // 1. 先沿用和边查询一致的时间窗，确保节点和边命中同一批次语义。
        // 2. 再按当前节点类型拼装对应 Cypher，分别兼容 device 和 tg 两种入口。
        // 3. 最后把主节点和一跳邻居统一转换成地图节点对象，保持现有接口结构不变。
        BatchTimeRange batchTimeRange = resolveBatchTimeRange(batchNo);
        NodeSelector nodeSelector = parseNodeSelector(nodeId);
        String cypher = buildNodesByNodeCypher(nodeSelector);

        Map<String, Object> params = createBatchRangeParams(batchTimeRange);
        params.put("nodeId", nodeSelector.getRawId());
        params.put("deviceType", nodeSelector.getDeviceType());
        params.put("limit", limit);
        log.info("history-map neo4j query, source={}, operation=listNodesByNode, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchStart", batchTimeRange.getBatchStart(),
                    "batchEnd", batchTimeRange.getBatchEnd(),
                    "nodeId", nodeSelector.getRawId(),
                    "deviceType", nodeSelector.getDeviceType(),
                    "limit", limit
            )).list();

            // 1. 先按查询结果构造主节点，确保返回结构和现有地图模块保持一致。
            // 2. 再逐条追加一跳邻居节点，供后续拓扑缓存或降级查询复用。
            List<HistoryMapGraphNodeDO> results = new ArrayList<HistoryMapGraphNodeDO>();
            boolean primaryAdded = false;
            for (Record record : records) {
                if (!primaryAdded) {
                    results.add(buildPrimaryNode(record));
                    primaryAdded = true;
                }
                results.add(buildRelatedNode(record));
            }
            return results;
        }
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listEdgesByViewport(String batchNo,
                                                           double west,
                                                           double south,
                                                           double east,
                                                           double north,
                                                           int limit) {
        // 1. 先按 BrandMeister 时态边筛出该小时仍然有效的 device->tg 关系。
        // 2. 再约束边两端节点都落在当前 bbox 内，复用现有视口关系展示逻辑。
        // 3. 最后返回统一边对象，供拓扑缓存导出或后续降级查询使用。
        BatchTimeRange batchTimeRange = resolveBatchTimeRange(batchNo);
        String cypher =
                "MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup) " +
                        "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                        "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                        "  AND r.start_time < $batchEnd " +
                        "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                        "  AND d.lon >= $west AND d.lon <= $east " +
                        "  AND d.lat >= $south AND d.lat <= $north " +
                        "  AND tg.lon >= $west AND tg.lon <= $east " +
                        "  AND tg.lat >= $south AND tg.lat <= $north " +
                        "RETURN " + buildEdgeReturnClause() +
                        "LIMIT $limit";

        Map<String, Object> params = createBatchRangeParams(batchTimeRange);
        params.put("west", west);
        params.put("south", south);
        params.put("east", east);
        params.put("north", north);
        params.put("limit", limit);
        log.info("history-map neo4j query, source={}, operation=listEdgesByViewport, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchStart", batchTimeRange.getBatchStart(),
                    "batchEnd", batchTimeRange.getBatchEnd(),
                    "west", west,
                    "south", south,
                    "east", east,
                    "north", north,
                    "limit", limit
            )).list();
            return convertEdgeRecords(records);
        }
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listAllEdgesByBatch(String batchNo) {
        // 1. 先按小时批次把 BrandMeister 时态边收敛到当前有效关系。
        // 2. 再排除缺失坐标的 device 或 tg，避免生成无法渲染的拓扑边。
        // 3. 最后统一输出 device->tg 的地图边对象，供拓扑缓存构建使用。
        BatchTimeRange batchTimeRange = resolveBatchTimeRange(batchNo);
        String cypher =
                "MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup) " +
                        "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                        "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                        "  AND r.start_time < $batchEnd " +
                        "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                        "RETURN " + buildEdgeReturnClause();

        Map<String, Object> params = createBatchRangeParams(batchTimeRange);
        log.info("history-map neo4j query, source={}, operation=listAllEdgesByBatch, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchStart", batchTimeRange.getBatchStart(),
                    "batchEnd", batchTimeRange.getBatchEnd()
            )).list();
            return convertEdgeRecords(records);
        }
    }

    @Override
    public List<HistoryMapGraphNodeDO> listAllNodesByBatch(String batchNo) {
        // 1. 先从当前批次有效的 BM_DEVICE_ACTIVE_ON_TG 边反推本批次真正参与地图展示的节点。
        // 2. 再把 bm_device 和 bm_talkgroup 统一映射成地图节点，并补充 bmDeviceType。
        // 3. 最后交给切片和拓扑缓存链路复用，避免地图构建阶段再拼接额外节点口径。
        BatchTimeRange batchTimeRange = resolveBatchTimeRange(batchNo);
        String cypher =
                "MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup) " +
                        "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                        "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                        "  AND r.start_time < $batchEnd " +
                        "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                        "WITH collect(DISTINCT d) AS devices, collect(DISTINCT tg) AS talkgroups " +
                        "UNWIND devices + talkgroups AS node " +
                        "RETURN DISTINCT " +
                        "       CASE WHEN node:bm_device THEN '" + DEVICE_PREFIX + "' + toString(node.device_type) + ':' + toString(node.node_id) " +
                        "            ELSE '" + TG_PREFIX + "' + toString(node.tg_id) END AS nodeId, " +
                        "       CASE WHEN node:bm_device THEN " +
                        "                CASE node.device_type " +
                        "                    WHEN 1 THEN 'repeater' " +
                        "                    WHEN 2 THEN 'hotspot' " +
                        "                    WHEN 3 THEN 'terminal' " +
                        "                    ELSE 'device' " +
                        "                END " +
                        "            ELSE 'tg' END AS bmDeviceType, " +
                        "       CASE WHEN node:bm_device THEN coalesce(node.callsign, toString(node.node_id)) " +
                        "            ELSE coalesce(node.name, toString(node.tg_id)) END AS callsign, " +
                        "       CASE WHEN node:bm_device THEN coalesce(node.city, node.callsign, toString(node.node_id)) " +
                        "            ELSE coalesce(node.name, toString(node.tg_id)) END AS location, " +
                        "       node.country AS country, " +
                        "       coalesce(node.connections, 0) AS connections, " +
                        "       node.lon AS longitude, " +
                        "       node.lat AS latitude";

        Map<String, Object> params = createBatchRangeParams(batchTimeRange);
        log.info("history-map neo4j query, source={}, operation=listAllNodesByBatch, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchStart", batchTimeRange.getBatchStart(),
                    "batchEnd", batchTimeRange.getBatchEnd()
            )).list();

            List<HistoryMapGraphNodeDO> results = new ArrayList<HistoryMapGraphNodeDO>(records.size());
            for (Record record : records) {
                results.add(toNode(record, false, "nodeId", "bmDeviceType", "callsign",
                        "location", "country", "connections", "longitude", "latitude"));
            }
            return results;
        }
    }

    private String buildEdgesByNodeCypher(NodeSelector nodeSelector) {
        if (nodeSelector.isTalkgroup()) {
            return "MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup {tg_id: toInteger($nodeId)}) " +
                    "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                    "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                    "  AND r.start_time < $batchEnd " +
                    "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                    "RETURN " + buildEdgeReturnClause() +
                    "LIMIT $limit";
        }
        return "MATCH (d:bm_device {device_type: $deviceType, node_id: toInteger($nodeId)})-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup) " +
                "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                "  AND r.start_time < $batchEnd " +
                "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                "RETURN " + buildEdgeReturnClause() +
                "LIMIT $limit";
    }

    private String buildNodesByNodeCypher(NodeSelector nodeSelector) {
        if (nodeSelector.isTalkgroup()) {
            return "MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup {tg_id: toInteger($nodeId)}) " +
                    "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                    "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                    "  AND r.start_time < $batchEnd " +
                    "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                    "RETURN '" + TG_PREFIX + "' + toString(tg.tg_id) AS primaryNodeId, " +
                    "       'tg' AS primaryBmDeviceType, " +
                    "       coalesce(tg.name, toString(tg.tg_id)) AS primaryCallsign, " +
                    "       coalesce(tg.name, toString(tg.tg_id)) AS primaryLocation, " +
                    "       tg.country AS primaryCountry, " +
                    "       coalesce(tg.connections, 0) AS primaryConnections, " +
                    "       tg.lon AS primaryLng, " +
                    "       tg.lat AS primaryLat, " +
                    "       '" + DEVICE_PREFIX + "' + toString(d.device_type) + ':' + toString(d.node_id) AS relatedNodeId, " +
                    "       CASE d.device_type " +
                    "           WHEN 1 THEN 'repeater' " +
                    "           WHEN 2 THEN 'hotspot' " +
                    "           WHEN 3 THEN 'terminal' " +
                    "           ELSE 'device' " +
                    "       END AS relatedBmDeviceType, " +
                    "       coalesce(d.callsign, toString(d.node_id)) AS relatedCallsign, " +
                    "       coalesce(d.city, d.callsign, toString(d.node_id)) AS relatedLocation, " +
                    "       d.country AS relatedCountry, " +
                    "       coalesce(d.connections, 0) AS relatedConnections, " +
                    "       d.lon AS relatedLng, " +
                    "       d.lat AS relatedLat " +
                    "LIMIT $limit";
        }
        return "MATCH (d:bm_device {device_type: $deviceType, node_id: toInteger($nodeId)})-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup) " +
                "WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL " +
                "  AND tg.lat IS NOT NULL AND tg.lon IS NOT NULL " +
                "  AND r.start_time < $batchEnd " +
                "  AND (r.end_time IS NULL OR r.end_time >= $batchStart) " +
                "RETURN '" + DEVICE_PREFIX + "' + toString(d.device_type) + ':' + toString(d.node_id) AS primaryNodeId, " +
                "       CASE d.device_type " +
                "           WHEN 1 THEN 'repeater' " +
                "           WHEN 2 THEN 'hotspot' " +
                "           WHEN 3 THEN 'terminal' " +
                "           ELSE 'device' " +
                "       END AS primaryBmDeviceType, " +
                "       coalesce(d.callsign, toString(d.node_id)) AS primaryCallsign, " +
                "       coalesce(d.city, d.callsign, toString(d.node_id)) AS primaryLocation, " +
                "       d.country AS primaryCountry, " +
                "       coalesce(d.connections, 0) AS primaryConnections, " +
                "       d.lon AS primaryLng, " +
                "       d.lat AS primaryLat, " +
                "       '" + TG_PREFIX + "' + toString(tg.tg_id) AS relatedNodeId, " +
                "       'tg' AS relatedBmDeviceType, " +
                "       coalesce(tg.name, toString(tg.tg_id)) AS relatedCallsign, " +
                "       coalesce(tg.name, toString(tg.tg_id)) AS relatedLocation, " +
                "       tg.country AS relatedCountry, " +
                "       coalesce(tg.connections, 0) AS relatedConnections, " +
                "       tg.lon AS relatedLng, " +
                "       tg.lat AS relatedLat " +
                "LIMIT $limit";
    }

    private String buildEdgeReturnClause() {
        return "'" + DEVICE_PREFIX + "' + toString(d.device_type) + ':' + toString(d.node_id) AS sourceNodeId, " +
                "'" + TG_PREFIX + "' + toString(tg.tg_id) AS targetNodeId, " +
                "d.lon AS sourceLng, " +
                "d.lat AS sourceLat, " +
                "tg.lon AS targetLng, " +
                "tg.lat AS targetLat, " +
                "'active' AS status, " +
                "'device_to_tg' AS direction, " +
                "true AS active ";
    }

    private HistoryMapGraphNodeDO buildPrimaryNode(Record record) {
        return toNode(record, true, "primaryNodeId", "primaryBmDeviceType", "primaryCallsign",
                "primaryLocation", "primaryCountry", "primaryConnections", "primaryLng", "primaryLat");
    }

    private HistoryMapGraphNodeDO buildRelatedNode(Record record) {
        return toNode(record, false, "relatedNodeId", "relatedBmDeviceType", "relatedCallsign",
                "relatedLocation", "relatedCountry", "relatedConnections", "relatedLng", "relatedLat");
    }

    private HistoryMapGraphNodeDO toNode(Record record,
                                         boolean primary,
                                         String nodeIdKey,
                                         String bmDeviceTypeKey,
                                         String callsignKey,
                                         String locationKey,
                                         String countryKey,
                                         String connectionsKey,
                                         String longitudeKey,
                                         String latitudeKey) {
        HistoryMapGraphNodeDO item = new HistoryMapGraphNodeDO();
        item.setNodeId(asString(record, nodeIdKey));
        item.setBmDeviceType(asString(record, bmDeviceTypeKey));
        item.setCallsign(asString(record, callsignKey));
        item.setLocation(asString(record, locationKey));
        item.setCountry(asString(record, countryKey));
        item.setConnections(asInteger(record, connectionsKey));
        item.setLongitude(asDouble(record, longitudeKey));
        item.setLatitude(asDouble(record, latitudeKey));
        item.setPrimary(primary);
        return item;
    }

    private Map<String, Object> createBatchRangeParams(BatchTimeRange batchTimeRange) {
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("batchStart", batchTimeRange.getBatchStart());
        params.put("batchEnd", batchTimeRange.getBatchEnd());
        return params;
    }

    private BatchTimeRange resolveBatchTimeRange(String batchNo) {
        // 1. 先把小时批次号解析成本地时间起点。
        // 2. 再统一换算成 [batchStart, batchEnd) 时间窗，供所有 BrandMeister Cypher 共用。
        LocalDateTime batchStart = LocalDateTime.parse(batchNo, BATCH_FORMATTER);
        return new BatchTimeRange(batchStart.toString(), batchStart.plusHours(1).toString());
    }

    private List<Map<String, Object>> buildBatchWindows(String startBatchNo, String endBatchNo) {
        LocalDateTime current = LocalDateTime.parse(startBatchNo, BATCH_FORMATTER);
        LocalDateTime end = LocalDateTime.parse(endBatchNo, BATCH_FORMATTER);
        List<Map<String, Object>> results = new ArrayList<Map<String, Object>>();

        while (!current.isAfter(end)) {
            Map<String, Object> item = new LinkedHashMap<String, Object>();
            item.put("batchNo", current.format(BATCH_FORMATTER));
            item.put("batchStart", current.toString());
            item.put("batchEnd", current.plusHours(1).toString());
            results.add(item);
            current = current.plusHours(1);
        }
        return results;
    }

    private NodeSelector parseNodeSelector(String nodeId) {
        // 1. 先校验 nodeId 非空，避免后续字符串切分产生隐式异常。
        // 2. 再按 tg:* 和 device:*:* 两种地图节点编码解析出查询选择器。
        // 3. 对格式不合法的节点标识直接抛出校验异常，便于前后端联调排查。
        if (!hasText(nodeId)) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "nodeId 不能为空");
        }

        if (nodeId.startsWith(TG_PREFIX)) {
            String rawId = nodeId.substring(TG_PREFIX.length());
            if (!rawId.matches("\\d+")) {
                throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "BrandMeister TG 节点标识格式不正确: " + nodeId);
            }
            return new NodeSelector(rawId, null, true);
        }

        if (nodeId.startsWith(DEVICE_PREFIX)) {
            String[] parts = nodeId.split(":");
            if (parts.length != 3 || !parts[1].matches("\\d+") || !parts[2].matches("\\d+")) {
                throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "BrandMeister 设备节点标识格式不正确: " + nodeId);
            }
            return new NodeSelector(parts[2], Integer.valueOf(parts[1]), false);
        }

        throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "不支持的 BrandMeister 节点标识: " + nodeId);
    }

    private static final class BatchTimeRange {

        private final String batchStart;

        private final String batchEnd;

        private BatchTimeRange(String batchStart, String batchEnd) {
            this.batchStart = batchStart;
            this.batchEnd = batchEnd;
        }

        public String getBatchStart() {
            return batchStart;
        }

        public String getBatchEnd() {
            return batchEnd;
        }
    }

    private static final class NodeSelector {

        private final String rawId;

        private final Integer deviceType;

        private final boolean talkgroup;

        private NodeSelector(String rawId, Integer deviceType, boolean talkgroup) {
            this.rawId = rawId;
            this.deviceType = deviceType;
            this.talkgroup = talkgroup;
        }

        public String getRawId() {
            return rawId;
        }

        public Integer getDeviceType() {
            return deviceType;
        }

        public boolean isTalkgroup() {
            return talkgroup;
        }
    }
}
