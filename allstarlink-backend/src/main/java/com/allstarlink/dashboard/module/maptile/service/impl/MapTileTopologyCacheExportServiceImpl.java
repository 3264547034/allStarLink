package com.allstarlink.dashboard.module.maptile.service.impl;

import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.dao.repository.HistoryMapGraphRepository;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyItemDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgeDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgesCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyNodeDto;
import com.allstarlink.dashboard.module.maptile.service.MapTileTopologyCacheExportService;
import com.allstarlink.dashboard.module.maptile.support.TilePathResolver;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 拓扑缓存导出服务实现。
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class MapTileTopologyCacheExportServiceImpl implements MapTileTopologyCacheExportService {

    private final HistoryMapGraphRepository historyMapGraphRepository;

    private final TilePathResolver tilePathResolver;

    private final ObjectMapper objectMapper;

    @Override
    public void exportTopologyCache(String source, String batchNo) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        List<HistoryMapGraphNodeDO> nodeDataObjects = historyMapGraphRepository.listAllNodesByBatch(sourceEnum, batchNo);
        List<HistoryMapGraphEdgeDO> edgeDataObjects = historyMapGraphRepository.listAllEdgesByBatch(sourceEnum, batchNo);
        log.info("export topology cache start, source={}, batchNo={}, rawNodeCount={}, rawEdgeCount={}",
                sourceEnum.getCode(), batchNo, nodeDataObjects.size(), edgeDataObjects.size());
        if (nodeDataObjects.isEmpty()) {
            throw new IllegalStateException("指定批次没有可用于导出的拓扑节点数据");
        }

        // 1. 先把批次全量节点和全量边从 Neo4j 一次性取出，保证缓存口径和 batchNo 一致。
        // 2. 再分别组装全量边缓存和节点邻接索引缓存，供前端视口筛选和点击聚焦复用。
        // 3. 最后把两类缓存统一写入本机文件目录，避免前台查询阶段再高频访问 Neo4j。
        Map<String, MapTileTopologyNodeDto> nodeMap = buildNodeMap(nodeDataObjects);
        List<MapTileTopologyEdgeDto> edges = buildTopologyEdges(edgeDataObjects, nodeMap);
        validateTopologyData(sourceEnum, batchNo, nodeDataObjects, edgeDataObjects, nodeMap, edges);
        writeEdgesCache(sourceEnum, batchNo, edges);
        writeAdjacencyCache(sourceEnum, batchNo, nodeMap, edges);

        log.info("拓扑缓存导出完成，batchNo={}, nodeCount={}, edgeCount={}", batchNo, nodeMap.size(), edges.size());
    }

    private Map<String, MapTileTopologyNodeDto> buildNodeMap(List<HistoryMapGraphNodeDO> nodeDataObjects) {
        Map<String, MapTileTopologyNodeDto> nodeMap = new LinkedHashMap<String, MapTileTopologyNodeDto>();
        for (HistoryMapGraphNodeDO item : nodeDataObjects) {
            if (item.getNodeId() == null || nodeMap.containsKey(item.getNodeId())) {
                continue;
            }

            MapTileTopologyNodeDto nodeDto = new MapTileTopologyNodeDto();
            nodeDto.setNodeId(item.getNodeId());
            nodeDto.setBmDeviceType(item.getBmDeviceType());
            nodeDto.setCallsign(item.getCallsign());
            nodeDto.setLocation(item.getLocation());
            nodeDto.setCountry(item.getCountry());
            nodeDto.setConnections(item.getConnections());
            nodeDto.setLongitude(item.getLongitude());
            nodeDto.setLatitude(item.getLatitude());
            nodeDto.setPrimary(Boolean.FALSE);
            nodeMap.put(nodeDto.getNodeId(), nodeDto);
        }
        return nodeMap;
    }

    private List<MapTileTopologyEdgeDto> buildTopologyEdges(List<HistoryMapGraphEdgeDO> edgeDataObjects,
                                                            Map<String, MapTileTopologyNodeDto> nodeMap) {
        List<MapTileTopologyEdgeDto> edgeDtos = new ArrayList<MapTileTopologyEdgeDto>(edgeDataObjects.size());
        for (HistoryMapGraphEdgeDO item : edgeDataObjects) {
            MapTileTopologyNodeDto sourceNode = nodeMap.get(item.getSourceNodeId());
            MapTileTopologyNodeDto targetNode = nodeMap.get(item.getTargetNodeId());
            if (sourceNode == null || targetNode == null) {
                continue;
            }

            MapTileTopologyEdgeDto edgeDto = new MapTileTopologyEdgeDto();
            edgeDto.setSourceNodeId(item.getSourceNodeId());
            edgeDto.setTargetNodeId(item.getTargetNodeId());
            edgeDto.setSourceLng(item.getSourceLng());
            edgeDto.setSourceLat(item.getSourceLat());
            edgeDto.setTargetLng(item.getTargetLng());
            edgeDto.setTargetLat(item.getTargetLat());
            edgeDto.setSourceCallsign(sourceNode.getCallsign());
            edgeDto.setTargetCallsign(targetNode.getCallsign());
            edgeDto.setSourceConnections(sourceNode.getConnections());
            edgeDto.setTargetConnections(targetNode.getConnections());
            edgeDto.setStatus(item.getStatus());
            edgeDto.setDirection(item.getDirection());
            edgeDto.setActive(item.getActive());
            edgeDtos.add(edgeDto);
        }
        return edgeDtos;
    }

    private void validateTopologyData(MapSourceEnum source,
                                      String batchNo,
                                      List<HistoryMapGraphNodeDO> nodeDataObjects,
                                      List<HistoryMapGraphEdgeDO> edgeDataObjects,
                                      Map<String, MapTileTopologyNodeDto> nodeMap,
                                      List<MapTileTopologyEdgeDto> edges) {
        if (nodeMap.isEmpty()) {
            log.error("export topology cache aborted, source={}, batchNo={}, nodeMap is empty, sampleNodeIds={}",
                    source.getCode(), batchNo, extractNodeIdSamples(nodeDataObjects));
            throw new IllegalStateException("拓扑节点缓存为空，请检查 Neo4j 节点唯一标识映射");
        }

        if (!edgeDataObjects.isEmpty() && edges.isEmpty()) {
            log.error("export topology cache aborted, source={}, batchNo={}, all edges filtered, sampleEdges={}, sampleNodeKeys={}",
                    source.getCode(), batchNo, extractEdgeSamples(edgeDataObjects), extractNodeKeySamples(nodeMap));
            throw new IllegalStateException("拓扑边缓存为空，请检查节点标识与边关系字段是否对齐");
        }
    }

    private List<String> extractNodeIdSamples(List<HistoryMapGraphNodeDO> nodeDataObjects) {
        List<String> samples = new ArrayList<String>();
        for (HistoryMapGraphNodeDO item : nodeDataObjects) {
            if (item == null) {
                continue;
            }
            samples.add(item.getNodeId());
            if (samples.size() >= 5) {
                break;
            }
        }
        return samples;
    }

    private List<String> extractNodeKeySamples(Map<String, MapTileTopologyNodeDto> nodeMap) {
        List<String> samples = new ArrayList<String>();
        for (String key : nodeMap.keySet()) {
            samples.add(key);
            if (samples.size() >= 5) {
                break;
            }
        }
        return samples;
    }

    private List<String> extractEdgeSamples(List<HistoryMapGraphEdgeDO> edgeDataObjects) {
        List<String> samples = new ArrayList<String>();
        for (HistoryMapGraphEdgeDO item : edgeDataObjects) {
            if (item == null) {
                continue;
            }
            samples.add(item.getSourceNodeId() + "->" + item.getTargetNodeId());
            if (samples.size() >= 5) {
                break;
            }
        }
        return samples;
    }

    private void writeEdgesCache(MapSourceEnum source, String batchNo, List<MapTileTopologyEdgeDto> edges) {
        MapTileTopologyEdgesCacheDto cacheDto = new MapTileTopologyEdgesCacheDto();
        cacheDto.setSource(source.getDisplayName());
        cacheDto.setBatchNo(batchNo);
        cacheDto.setGeneratedAt(LocalDateTime.now().toString());
        cacheDto.setEdges(edges);
        writeJson(tilePathResolver.resolveTopologyEdgesPath(source, batchNo), cacheDto);
    }

    private void writeAdjacencyCache(MapSourceEnum source,
                                     String batchNo,
                                     Map<String, MapTileTopologyNodeDto> nodeMap,
                                     List<MapTileTopologyEdgeDto> edges) {
        Map<String, MapTileTopologyAdjacencyItemDto> adjacencyMap =
                new LinkedHashMap<String, MapTileTopologyAdjacencyItemDto>(nodeMap.size());
        for (Map.Entry<String, MapTileTopologyNodeDto> entry : nodeMap.entrySet()) {
            MapTileTopologyAdjacencyItemDto itemDto = new MapTileTopologyAdjacencyItemDto();
            itemDto.setNode(copyNode(entry.getValue()));
            itemDto.setNeighbors(new ArrayList<MapTileTopologyNodeDto>());
            itemDto.setEdges(new ArrayList<MapTileTopologyEdgeDto>());
            adjacencyMap.put(entry.getKey(), itemDto);
        }

        for (MapTileTopologyEdgeDto item : edges) {
            appendAdjacencyItem(adjacencyMap, item.getSourceNodeId(), item.getTargetNodeId(), nodeMap, item, true);
            appendAdjacencyItem(adjacencyMap, item.getTargetNodeId(), item.getSourceNodeId(), nodeMap, item, false);
        }

        MapTileTopologyAdjacencyCacheDto cacheDto = new MapTileTopologyAdjacencyCacheDto();
        cacheDto.setSource(source.getDisplayName());
        cacheDto.setBatchNo(batchNo);
        cacheDto.setGeneratedAt(LocalDateTime.now().toString());
        cacheDto.setNodes(adjacencyMap);
        writeJson(tilePathResolver.resolveTopologyAdjacencyPath(source, batchNo), cacheDto);
    }

    private void appendAdjacencyItem(Map<String, MapTileTopologyAdjacencyItemDto> adjacencyMap,
                                     String ownerNodeId,
                                     String neighborNodeId,
                                     Map<String, MapTileTopologyNodeDto> nodeMap,
                                     MapTileTopologyEdgeDto edgeDto,
                                     boolean keepDirection) {
        MapTileTopologyAdjacencyItemDto itemDto = adjacencyMap.get(ownerNodeId);
        MapTileTopologyNodeDto neighborNode = nodeMap.get(neighborNodeId);
        if (itemDto == null || neighborNode == null) {
            return;
        }

        if (!containsNeighbor(itemDto.getNeighbors(), neighborNodeId)) {
            itemDto.getNeighbors().add(copyNode(neighborNode));
        }

        MapTileTopologyEdgeDto copiedEdge = copyEdge(edgeDto, keepDirection);
        itemDto.getEdges().add(copiedEdge);
    }

    private boolean containsNeighbor(List<MapTileTopologyNodeDto> neighbors, String nodeId) {
        for (MapTileTopologyNodeDto item : neighbors) {
            if (nodeId != null && nodeId.equals(item.getNodeId())) {
                return true;
            }
        }
        return false;
    }

    private MapTileTopologyNodeDto copyNode(MapTileTopologyNodeDto source) {
        MapTileTopologyNodeDto nodeDto = new MapTileTopologyNodeDto();
        nodeDto.setNodeId(source.getNodeId());
        nodeDto.setBmDeviceType(source.getBmDeviceType());
        nodeDto.setCallsign(source.getCallsign());
        nodeDto.setLocation(source.getLocation());
        nodeDto.setCountry(source.getCountry());
        nodeDto.setConnections(source.getConnections());
        nodeDto.setLongitude(source.getLongitude());
        nodeDto.setLatitude(source.getLatitude());
        nodeDto.setPrimary(source.getPrimary());
        return nodeDto;
    }

    private MapTileTopologyEdgeDto copyEdge(MapTileTopologyEdgeDto source, boolean keepDirection) {
        MapTileTopologyEdgeDto edgeDto = new MapTileTopologyEdgeDto();
        if (keepDirection) {
            edgeDto.setSourceNodeId(source.getSourceNodeId());
            edgeDto.setTargetNodeId(source.getTargetNodeId());
            edgeDto.setSourceLng(source.getSourceLng());
            edgeDto.setSourceLat(source.getSourceLat());
            edgeDto.setTargetLng(source.getTargetLng());
            edgeDto.setTargetLat(source.getTargetLat());
            edgeDto.setSourceCallsign(source.getSourceCallsign());
            edgeDto.setTargetCallsign(source.getTargetCallsign());
            edgeDto.setSourceConnections(source.getSourceConnections());
            edgeDto.setTargetConnections(source.getTargetConnections());
        } else {
            edgeDto.setSourceNodeId(source.getTargetNodeId());
            edgeDto.setTargetNodeId(source.getSourceNodeId());
            edgeDto.setSourceLng(source.getTargetLng());
            edgeDto.setSourceLat(source.getTargetLat());
            edgeDto.setTargetLng(source.getSourceLng());
            edgeDto.setTargetLat(source.getSourceLat());
            edgeDto.setSourceCallsign(source.getTargetCallsign());
            edgeDto.setTargetCallsign(source.getSourceCallsign());
            edgeDto.setSourceConnections(source.getTargetConnections());
            edgeDto.setTargetConnections(source.getSourceConnections());
        }
        edgeDto.setStatus(source.getStatus());
        edgeDto.setDirection(source.getDirection());
        edgeDto.setActive(source.getActive());
        return edgeDto;
    }

    private void writeJson(Path path, Object payload) {
        try {
            Files.createDirectories(path.getParent());
            objectMapper.writeValue(path.toFile(), payload);
        } catch (IOException exception) {
            throw new IllegalStateException("写入拓扑缓存文件失败: " + path, exception);
        }
    }
}
