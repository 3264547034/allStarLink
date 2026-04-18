package com.allstarlink.dashboard.module.map.dao.repository.impl;

import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.dao.repository.HistoryMapGraphRepository;
import lombok.RequiredArgsConstructor;
import org.neo4j.driver.Driver;
import org.neo4j.driver.Record;
import org.neo4j.driver.Session;
import org.neo4j.driver.Values;
import org.springframework.stereotype.Repository;

import java.util.ArrayList;
import java.util.List;

/**
 * 历史地图 Neo4j 查询仓储实现。
 */
@Repository
@RequiredArgsConstructor
public class HistoryMapGraphRepositoryImpl implements HistoryMapGraphRepository {

    private final Driver neo4jDriver;

    @Override
    public List<HistoryMapGraphEdgeDO> listEdgesByNode(String batchNo, String nodeId, int limit) {
        String uniqueId = nodeId + "_" + batchNo;
        String cypher =
                "MATCH (n:Node {unique_id: $uniqueId})-[r:CONNECTED_TO]-(m:Node) " +
                        "RETURN startNode(r).node_id AS sourceNodeId, " +
                        "       endNode(r).node_id AS targetNodeId, " +
                        "       startNode(r).lon AS sourceLng, " +
                        "       startNode(r).lat AS sourceLat, " +
                        "       endNode(r).lon AS targetLng, " +
                        "       endNode(r).lat AS targetLat, " +
                        "       r.status AS status, " +
                        "       r.direction AS direction, " +
                        "       r.active AS active " +
                        "LIMIT $limit";

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, Values.parameters(
                    "uniqueId", uniqueId,
                    "limit", limit
            )).list();

            List<HistoryMapGraphEdgeDO> results = new ArrayList<HistoryMapGraphEdgeDO>(records.size());
            for (Record record : records) {
                HistoryMapGraphEdgeDO item = new HistoryMapGraphEdgeDO();
                item.setSourceNodeId(asString(record, "sourceNodeId"));
                item.setTargetNodeId(asString(record, "targetNodeId"));
                item.setSourceLng(asDouble(record, "sourceLng"));
                item.setSourceLat(asDouble(record, "sourceLat"));
                item.setTargetLng(asDouble(record, "targetLng"));
                item.setTargetLat(asDouble(record, "targetLat"));
                item.setStatus(asString(record, "status"));
                item.setDirection(asString(record, "direction"));
                item.setActive(asBoolean(record, "active"));
                results.add(item);
            }
            return results;
        }
    }

    @Override
    public List<HistoryMapGraphNodeDO> listNodesByNode(String batchNo, String nodeId, int limit) {
        String uniqueId = nodeId + "_" + batchNo;
        String cypher =
                "MATCH (n:Node {unique_id: $uniqueId})-[r:CONNECTED_TO]-(m:Node) " +
                        "RETURN n.node_id AS primaryNodeId, " +
                        "       n.callsign AS primaryCallsign, " +
                        "       coalesce(n.location_desc, n.siteName) AS primaryLocation, " +
                        "       n.connections AS primaryConnections, " +
                        "       n.lon AS primaryLng, " +
                        "       n.lat AS primaryLat, " +
                        "       m.node_id AS relatedNodeId, " +
                        "       m.callsign AS relatedCallsign, " +
                        "       coalesce(m.location_desc, m.siteName) AS relatedLocation, " +
                        "       m.connections AS relatedConnections, " +
                        "       m.lon AS relatedLng, " +
                        "       m.lat AS relatedLat " +
                        "LIMIT $limit";

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, Values.parameters(
                    "uniqueId", uniqueId,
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
                        "  AND src.lon >= $west AND src.lon <= $east " +
                        "  AND src.lat >= $south AND src.lat <= $north " +
                        "  AND dst.lon >= $west AND dst.lon <= $east " +
                        "  AND dst.lat >= $south AND dst.lat <= $north " +
                        "RETURN src.node_id AS sourceNodeId, " +
                        "       dst.node_id AS targetNodeId, " +
                        "       src.lon AS sourceLng, " +
                        "       src.lat AS sourceLat, " +
                        "       dst.lon AS targetLng, " +
                        "       dst.lat AS targetLat, " +
                        "       r.status AS status, " +
                        "       r.direction AS direction, " +
                        "       r.active AS active " +
                        "LIMIT $limit";

        try (Session session = neo4jDriver.session()) {
            List<Record> records = session.run(cypher, Values.parameters(
                    "batchNo", batchNo,
                    "west", west,
                    "south", south,
                    "east", east,
                    "north", north,
                    "limit", limit
            )).list();

            List<HistoryMapGraphEdgeDO> results = new ArrayList<HistoryMapGraphEdgeDO>(records.size());
            for (Record record : records) {
                HistoryMapGraphEdgeDO item = new HistoryMapGraphEdgeDO();
                item.setSourceNodeId(asString(record, "sourceNodeId"));
                item.setTargetNodeId(asString(record, "targetNodeId"));
                item.setSourceLng(asDouble(record, "sourceLng"));
                item.setSourceLat(asDouble(record, "sourceLat"));
                item.setTargetLng(asDouble(record, "targetLng"));
                item.setTargetLat(asDouble(record, "targetLat"));
                item.setStatus(asString(record, "status"));
                item.setDirection(asString(record, "direction"));
                item.setActive(asBoolean(record, "active"));
                results.add(item);
            }
            return results;
        }
    }

    private String asString(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asString();
    }

    private Double asDouble(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asDouble();
    }

    private Integer asInteger(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asInt();
    }

    private Boolean asBoolean(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asBoolean();
    }
}
