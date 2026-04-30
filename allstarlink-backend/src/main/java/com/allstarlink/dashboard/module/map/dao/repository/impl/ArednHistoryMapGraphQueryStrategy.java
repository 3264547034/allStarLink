package com.allstarlink.dashboard.module.map.dao.repository.impl;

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

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * AREDN 历史地图图查询策略。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ArednHistoryMapGraphQueryStrategy extends AbstractHistoryMapGraphQueryStrategy {

    private static final String NODE_TYPE = "Aredn";

    @Autowired(required = false)
    private Driver neo4jDriver;

    @Override
    public MapSourceEnum getSource() {
        return MapSourceEnum.AREDN;
    }

    @Override
    public List<String> listAvailableBatchNos(String startBatchNo, String endBatchNo) {
        // 1. 只按 node_type 和 batch_no 范围扫描近 7 天节点，避免拉取节点详情。
        // 2. 同时要求经纬度非空，保证返回批次确实具备地图点位展示条件。
        // 3. 最后只返回去重后的 batchNo，交给上层合成本地构建状态。
        String cypher =
                "MATCH (n:Node) " +
                        "WHERE n.node_type = $nodeType " +
                        "  AND n.batch_no >= $startBatchNo " +
                        "  AND n.batch_no <= $endBatchNo " +
                        "  AND n.lat IS NOT NULL " +
                        "  AND n.lon IS NOT NULL " +
                        "RETURN DISTINCT toString(n.batch_no) AS batchNo " +
                        "ORDER BY batchNo ASC";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("nodeType", NODE_TYPE);
        params.put("startBatchNo", startBatchNo);
        params.put("endBatchNo", endBatchNo);
        log.info("history-map neo4j query, source={}, operation=listAvailableBatchNos, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "nodeType", NODE_TYPE,
                    "startBatchNo", startBatchNo,
                    "endBatchNo", endBatchNo
            )).list();
            List<String> results = new ArrayList<String>(records.size());
            for (Record record : records) {
                results.add(asString(record, "batchNo"));
            }
            return results;
        }
    }

    @Override
    public List<HistoryMapGraphEdgeDO> listEdgesByNode(String batchNo, String nodeId, int limit) {
        String uniqueId = nodeId + "_" + batchNo;
        String cypher =
                "MATCH (n:Node {unique_id: $uniqueId, node_type: $nodeType})-[r:CONNECTED_TO]-(m:Node {node_type: $nodeType}) " +
                        "RETURN startNode(r).name AS sourceNodeId, " +
                        "       endNode(r).name AS targetNodeId, " +
                        "       startNode(r).lon AS sourceLng, " +
                        "       startNode(r).lat AS sourceLat, " +
                        "       endNode(r).lon AS targetLng, " +
                        "       endNode(r).lat AS targetLat, " +
                        "       r.status AS status, " +
                        "       r.direction AS direction, " +
                        "       r.active AS active " +
                        "LIMIT $limit";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("uniqueId", uniqueId);
        params.put("nodeType", NODE_TYPE);
        params.put("limit", limit);
        log.info("history-map neo4j query, source={}, operation=listEdgesByNode, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "uniqueId", uniqueId,
                    "nodeType", NODE_TYPE,
                    "limit", limit
            )).list();
            return convertEdgeRecords(records);
        }
    }

    @Override
    public List<HistoryMapGraphNodeDO> listNodesByNode(String batchNo, String nodeId, int limit) {
        String uniqueId = nodeId + "_" + batchNo;
        String cypher =
                "MATCH (n:Node {unique_id: $uniqueId, node_type: $nodeType})-[r:CONNECTED_TO]-(m:Node {node_type: $nodeType}) " +
                        "RETURN n.name AS primaryNodeId, " +
                        "       coalesce(n.callsign, n.name) AS primaryCallsign, " +
                        "       coalesce(n.location_desc, n.siteName, n.name) AS primaryLocation, " +
                        "       n.connections AS primaryConnections, " +
                        "       n.lon AS primaryLng, " +
                        "       n.lat AS primaryLat, " +
                        "       m.name AS relatedNodeId, " +
                        "       coalesce(m.callsign, m.name) AS relatedCallsign, " +
                        "       coalesce(m.location_desc, m.siteName, m.name) AS relatedLocation, " +
                        "       m.connections AS relatedConnections, " +
                        "       m.lon AS relatedLng, " +
                        "       m.lat AS relatedLat " +
                        "LIMIT $limit";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("uniqueId", uniqueId);
        params.put("nodeType", NODE_TYPE);
        params.put("limit", limit);
        log.info("history-map neo4j query, source={}, operation=listNodesByNode, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "uniqueId", uniqueId,
                    "nodeType", NODE_TYPE,
                    "limit", limit
            )).list();

            List<HistoryMapGraphNodeDO> results = new ArrayList<HistoryMapGraphNodeDO>();
            boolean primaryAdded = false;
            for (Record record : records) {
                if (!primaryAdded) {
                    HistoryMapGraphNodeDO primaryNode = new HistoryMapGraphNodeDO();
                    primaryNode.setNodeId(asString(record, "primaryNodeId"));
                    primaryNode.setCallsign(asString(record, "primaryCallsign"));
                    primaryNode.setLocation(asString(record, "primaryLocation"));
                    primaryNode.setConnections(asInteger(record, "primaryConnections"));
                    primaryNode.setLongitude(asDouble(record, "primaryLng"));
                    primaryNode.setLatitude(asDouble(record, "primaryLat"));
                    primaryNode.setPrimary(Boolean.TRUE);
                    results.add(primaryNode);
                    primaryAdded = true;
                }

                HistoryMapGraphNodeDO relatedNode = new HistoryMapGraphNodeDO();
                relatedNode.setNodeId(asString(record, "relatedNodeId"));
                relatedNode.setCallsign(asString(record, "relatedCallsign"));
                relatedNode.setLocation(asString(record, "relatedLocation"));
                relatedNode.setConnections(asInteger(record, "relatedConnections"));
                relatedNode.setLongitude(asDouble(record, "relatedLng"));
                relatedNode.setLatitude(asDouble(record, "relatedLat"));
                relatedNode.setPrimary(Boolean.FALSE);
                results.add(relatedNode);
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
        String cypher =
                "MATCH (src:Node)-[r:CONNECTED_TO]->(dst:Node) " +
                        "WHERE src.batch_no = $batchNo " +
                        "  AND dst.batch_no = $batchNo " +
                        "  AND r.batch_no = $batchNo " +
                        "  AND src.node_type = $nodeType " +
                        "  AND dst.node_type = $nodeType " +
                        "  AND src.lon >= $west AND src.lon <= $east " +
                        "  AND src.lat >= $south AND src.lat <= $north " +
                        "  AND dst.lon >= $west AND dst.lon <= $east " +
                        "  AND dst.lat >= $south AND dst.lat <= $north " +
                        "RETURN src.name AS sourceNodeId, " +
                        "       dst.name AS targetNodeId, " +
                        "       src.lon AS sourceLng, " +
                        "       src.lat AS sourceLat, " +
                        "       dst.lon AS targetLng, " +
                        "       dst.lat AS targetLat, " +
                        "       r.status AS status, " +
                        "       r.direction AS direction, " +
                        "       r.active AS active " +
                        "LIMIT $limit";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("batchNo", batchNo);
        params.put("nodeType", NODE_TYPE);
        params.put("west", west);
        params.put("south", south);
        params.put("east", east);
        params.put("north", north);
        params.put("limit", limit);
        log.info("history-map neo4j query, source={}, operation=listEdgesByViewport, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchNo", batchNo,
                    "nodeType", NODE_TYPE,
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
        String cypher =
                "MATCH (src:Node)-[r:CONNECTED_TO]->(dst:Node) " +
                        "WHERE src.batch_no = $batchNo " +
                        "  AND dst.batch_no = $batchNo " +
                        "  AND r.batch_no = $batchNo " +
                        "  AND src.node_type = $nodeType " +
                        "  AND dst.node_type = $nodeType " +
                        "RETURN src.name AS sourceNodeId, " +
                        "       dst.name AS targetNodeId, " +
                        "       src.lon AS sourceLng, " +
                        "       src.lat AS sourceLat, " +
                        "       dst.lon AS targetLng, " +
                        "       dst.lat AS targetLat, " +
                        "       coalesce(src.callsign, src.name) AS sourceCallsign, " +
                        "       coalesce(dst.callsign, dst.name) AS targetCallsign, " +
                        "       src.connections AS sourceConnections, " +
                        "       dst.connections AS targetConnections, " +
                        "       r.status AS status, " +
                        "       r.direction AS direction, " +
                        "       r.active AS active";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("batchNo", batchNo);
        params.put("nodeType", NODE_TYPE);
        log.info("history-map neo4j query, source={}, operation=listAllEdgesByBatch, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchNo", batchNo,
                    "nodeType", NODE_TYPE
            )).list();
            return convertEdgeRecords(records);
        }
    }

    @Override
    public List<HistoryMapGraphNodeDO> listAllNodesByBatch(String batchNo) {
        String cypher =
                "MATCH (n:Node) " +
                        "WHERE n.batch_no = $batchNo " +
                        "  AND n.node_type = $nodeType " +
                        "RETURN n.name AS nodeId, " +
                        "       coalesce(n.callsign, n.name) AS callsign, " +
                        "       coalesce(n.location_desc, n.siteName, n.name) AS location, " +
                        "       n.country AS country, " +
                        "       n.connections AS connections, " +
                        "       n.lon AS longitude, " +
                        "       n.lat AS latitude";
        Map<String, Object> params = new LinkedHashMap<String, Object>();
        params.put("batchNo", batchNo);
        params.put("nodeType", NODE_TYPE);
        log.info("history-map neo4j query, source={}, operation=listAllNodesByBatch, cypher={}",
                getSource().getCode(), renderCypher(cypher, params));

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, parameters(
                    "batchNo", batchNo,
                    "nodeType", NODE_TYPE
            )).list();

            List<HistoryMapGraphNodeDO> results = new ArrayList<HistoryMapGraphNodeDO>(records.size());
            for (Record record : records) {
                HistoryMapGraphNodeDO item = new HistoryMapGraphNodeDO();
                item.setNodeId(asString(record, "nodeId"));
                item.setCallsign(asString(record, "callsign"));
                item.setLocation(asString(record, "location"));
                item.setCountry(asString(record, "country"));
                item.setConnections(asInteger(record, "connections"));
                item.setLongitude(asDouble(record, "longitude"));
                item.setLatitude(asDouble(record, "latitude"));
                item.setPrimary(Boolean.FALSE);
                results.add(item);
            }
            return results;
        }
    }
}
