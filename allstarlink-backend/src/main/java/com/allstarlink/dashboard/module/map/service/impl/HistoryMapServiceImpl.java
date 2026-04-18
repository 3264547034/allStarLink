package com.allstarlink.dashboard.module.map.service.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.converter.HistoryMapConverter;
import com.allstarlink.dashboard.module.map.dao.mapper.HistoryMapBatchMapper;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchItemResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapEdgeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeEdgesResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;
import com.allstarlink.dashboard.module.map.service.HistoryMapService;
import com.allstarlink.dashboard.module.map.support.HistoryMapTopologyCacheReader;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyItemDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgeDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgesCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyNodeDto;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 历史地图服务实现。
 */
@Service
@RequiredArgsConstructor
public class HistoryMapServiceImpl implements HistoryMapService {

    private static final DateTimeFormatter DATE_FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    private static final DateTimeFormatter DATE_KEY_FORMATTER = DateTimeFormatter.ofPattern("yyyyMMdd");

    private static final int DEFAULT_NODE_LIMIT = 100;

    private static final int VIEWPORT_SUMMARY_ZOOM = 5;

    private static final int VIEWPORT_DETAIL_ZOOM = 8;

    private static final int SUMMARY_EDGE_LIMIT = 200;

    private static final int DETAIL_EDGE_LIMIT = 800;

    private final HistoryMapBatchMapper historyMapBatchMapper;

    private final HistoryMapConverter historyMapConverter;

    private final HistoryMapTopologyCacheReader historyMapTopologyCacheReader;

    @Value("${map.history.allstarlink.tile-url-pattern:/tiles/allstarlink/{batchNo}/{z}/{x}/{y}.pbf}")
    private String tileUrlPattern;

    @Value("${map.history.allstarlink.layer-name:allstarlink_points}")
    private String tileLayerName;

    @Value("${map.history.allstarlink.min-zoom:0}")
    private Integer minZoom;

    @Value("${map.history.allstarlink.max-zoom:14}")
    private Integer maxZoom;

    @Value("${map.history.allstarlink.default-center-lng:0}")
    private Double defaultCenterLng;

    @Value("${map.history.allstarlink.default-center-lat:20}")
    private Double defaultCenterLat;

    @Value("${map.history.allstarlink.default-zoom:2}")
    private Integer defaultZoom;

    @Override
    public HistoryMapBatchListResponse listAllStarLinkBatches(String date) {
        LocalDate targetDate = parseDate(date);
        List<String> batchNos = historyMapBatchMapper.selectBatchNosByDateKey(targetDate.format(DATE_KEY_FORMATTER));

        List<HistoryMapBatchItemResponse> items = batchNos.stream()
                .map(historyMapConverter::toBatchItem)
                .collect(Collectors.toList());

        HistoryMapBatchListResponse response = new HistoryMapBatchListResponse();
        response.setSource("ALLSTARLINK");
        response.setDate(targetDate.format(DATE_FORMATTER));
        response.setBatches(items);
        return response;
    }

    @Override
    public HistoryMapTileMetaResponse getAllStarLinkTileMeta(String batchNo) {
        validateBatchNo(batchNo);

        HistoryMapTileMetaResponse response = new HistoryMapTileMetaResponse();
        response.setBatchNo(batchNo);
        response.setTileSetVersion(batchNo);
        response.setTileUrl(tileUrlPattern.replace("{batchNo}", batchNo));
        response.setLayerName(tileLayerName);
        response.setMinZoom(minZoom);
        response.setMaxZoom(maxZoom);

        List<Double> center = new ArrayList<Double>(2);
        center.add(defaultCenterLng);
        center.add(defaultCenterLat);
        response.setDefaultCenter(center);
        response.setDefaultZoom(defaultZoom);
        return response;
    }

    @Override
    public HistoryMapNodeEdgesResponse getAllStarLinkEdgesByNode(String batchNo, String nodeId, Integer limit) {
        validateBatchNo(batchNo);
        if (nodeId == null || nodeId.trim().isEmpty()) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "nodeId 不能为空");
        }

        int resolvedLimit = limit == null || limit <= 0 ? DEFAULT_NODE_LIMIT : limit;
        MapTileTopologyAdjacencyItemDto itemDto = historyMapTopologyCacheReader.readAdjacencyItem(batchNo, nodeId);

        // 1. 先从邻接索引缓存中直接取出该节点的一跳关系，不再实时查询 Neo4j。
        // 2. 再按 limit 截断邻居和边，保证前端点击聚焦时返回量可控。
        // 3. 最后统一转换成节点响应和边响应，前端不需要感知数据来源已切到缓存文件。
        List<MapTileTopologyNodeDto> neighborNodes = itemDto.getNeighbors() == null
                ? Collections.<MapTileTopologyNodeDto>emptyList()
                : itemDto.getNeighbors();
        List<MapTileTopologyEdgeDto> neighborEdges = itemDto.getEdges() == null
                ? Collections.<MapTileTopologyEdgeDto>emptyList()
                : itemDto.getEdges();

        List<HistoryMapNodeResponse> nodeResponses = new ArrayList<HistoryMapNodeResponse>();
        nodeResponses.add(toNodeResponse(itemDto.getNode(), true));
        for (MapTileTopologyNodeDto item : limitNodes(neighborNodes, resolvedLimit)) {
            nodeResponses.add(toNodeResponse(item, false));
        }

        List<HistoryMapEdgeResponse> edgeResponses = limitEdges(neighborEdges, resolvedLimit).stream()
                .map(this::toEdgeResponse)
                .collect(Collectors.toList());

        HistoryMapNodeEdgesResponse response = new HistoryMapNodeEdgesResponse();
        response.setBatchNo(batchNo);
        response.setNodeId(nodeId);
        response.setNodes(nodeResponses);
        response.setEdges(edgeResponses);
        response.setDegraded(neighborEdges.size() > resolvedLimit);
        return response;
    }

    @Override
    public HistoryMapTopNodeListResponse getAllStarLinkTopNodes(String batchNo, Integer limit) {
        validateBatchNo(batchNo);

        int resolvedLimit = limit == null || limit <= 0 ? 20 : Math.min(limit, 100);
        MapTileTopologyAdjacencyCacheDto cacheDto = historyMapTopologyCacheReader.readAdjacencyCache(batchNo);

        // 1. 先读取当前批次的一跳邻接缓存，避免前台表格查询再回源 Neo4j。
        // 2. 再按节点连接数倒序排序，取出当前批次最活跃的前 N 个节点。
        // 3. 最后统一映射成表格响应对象，供前端直接展示并支持“定位”动作。
        List<HistoryMapTopNodeResponse> nodes = new ArrayList<HistoryMapTopNodeResponse>();
        if (cacheDto.getNodes() != null && !cacheDto.getNodes().isEmpty()) {
            nodes = cacheDto.getNodes().values().stream()
                    .map(this::toTopNodeResponse)
                    .sorted(Comparator
                            .comparing(HistoryMapTopNodeResponse::getConnections, Comparator.nullsLast(Comparator.reverseOrder()))
                            .thenComparing(HistoryMapTopNodeResponse::getNodeId, Comparator.nullsLast(String::compareTo)))
                    .limit(resolvedLimit)
                    .collect(Collectors.toList());
        }

        HistoryMapTopNodeListResponse response = new HistoryMapTopNodeListResponse();
        response.setBatchNo(batchNo);
        response.setLimit(resolvedLimit);
        response.setNodes(nodes);
        return response;
    }

    @Override
    public HistoryMapViewportEdgesResponse getAllStarLinkEdgesByViewport(String batchNo,
                                                                         Double west,
                                                                         Double south,
                                                                         Double east,
                                                                         Double north,
                                                                         Integer zoom,
                                                                         Integer limit) {
        validateBatchNo(batchNo);
        validateBounds(west, south, east, north);

        int resolvedZoom = zoom == null ? 0 : zoom;
        int finalLimit = resolveViewportLimit(resolvedZoom, limit);
        if (finalLimit <= 0) {
            HistoryMapViewportEdgesResponse emptyResponse = new HistoryMapViewportEdgesResponse();
            emptyResponse.setBatchNo(batchNo);
            emptyResponse.setZoom(resolvedZoom);
            emptyResponse.setLimit(0);
            emptyResponse.setTruncated(false);
            emptyResponse.setDegraded(false);
            emptyResponse.setEdges(Collections.<HistoryMapEdgeResponse>emptyList());
            return emptyResponse;
        }

        MapTileTopologyEdgesCacheDto cacheDto = historyMapTopologyCacheReader.readEdgesCache(batchNo);
        List<MapTileTopologyEdgeDto> viewportEdges = filterEdgesByViewport(cacheDto.getEdges(), west, south, east, north);
        List<HistoryMapEdgeResponse> rankedEdges = rankViewportEdges(viewportEdges, finalLimit);

        HistoryMapViewportEdgesResponse response = new HistoryMapViewportEdgesResponse();
        response.setBatchNo(batchNo);
        response.setZoom(resolvedZoom);
        response.setLimit(finalLimit);
        response.setTruncated(viewportEdges.size() > finalLimit);
        response.setDegraded(viewportEdges.size() > finalLimit);
        response.setEdges(rankedEdges);
        return response;
    }

    private List<MapTileTopologyEdgeDto> filterEdgesByViewport(List<MapTileTopologyEdgeDto> edges,
                                                               Double west,
                                                               Double south,
                                                               Double east,
                                                               Double north) {
        if (edges == null || edges.isEmpty()) {
            return Collections.emptyList();
        }

        List<MapTileTopologyEdgeDto> filtered = new ArrayList<MapTileTopologyEdgeDto>();
        for (MapTileTopologyEdgeDto item : edges) {
            if (item.getSourceLng() == null || item.getSourceLat() == null
                    || item.getTargetLng() == null || item.getTargetLat() == null) {
                continue;
            }

            if (item.getSourceLng() >= west && item.getSourceLng() <= east
                    && item.getSourceLat() >= south && item.getSourceLat() <= north
                    && item.getTargetLng() >= west && item.getTargetLng() <= east
                    && item.getTargetLat() >= south && item.getTargetLat() <= north) {
                filtered.add(item);
            }
        }
        return filtered;
    }

    private List<HistoryMapEdgeResponse> rankViewportEdges(List<MapTileTopologyEdgeDto> viewportEdges, int finalLimit) {
        if (viewportEdges.isEmpty()) {
            return Collections.emptyList();
        }

        Map<String, Integer> degreeMap = new HashMap<String, Integer>();
        for (MapTileTopologyEdgeDto item : viewportEdges) {
            incrementDegree(degreeMap, item.getSourceNodeId());
            incrementDegree(degreeMap, item.getTargetNodeId());
        }

        List<HistoryMapEdgeResponse> rankedEdges = new ArrayList<HistoryMapEdgeResponse>(viewportEdges.size());
        for (MapTileTopologyEdgeDto item : viewportEdges) {
            HistoryMapEdgeResponse response = toEdgeResponse(item);
            int sourceDegree = getDegree(degreeMap, item.getSourceNodeId());
            int targetDegree = getDegree(degreeMap, item.getTargetNodeId());
            response.setSourceDegree(sourceDegree);
            response.setTargetDegree(targetDegree);
            response.setEdgeWeight(sourceDegree + targetDegree);
            rankedEdges.add(response);
        }

        rankedEdges.sort(Comparator
                .comparing(HistoryMapEdgeResponse::getEdgeWeight, Comparator.nullsLast(Comparator.reverseOrder()))
                .thenComparing(HistoryMapEdgeResponse::getSourceNodeId, Comparator.nullsLast(String::compareTo))
                .thenComparing(HistoryMapEdgeResponse::getTargetNodeId, Comparator.nullsLast(String::compareTo)));

        if (rankedEdges.size() <= finalLimit) {
            return rankedEdges;
        }
        return new ArrayList<HistoryMapEdgeResponse>(rankedEdges.subList(0, finalLimit));
    }

    private List<MapTileTopologyNodeDto> limitNodes(List<MapTileTopologyNodeDto> nodes, int limit) {
        if (nodes.size() <= limit) {
            return nodes;
        }
        return new ArrayList<MapTileTopologyNodeDto>(nodes.subList(0, limit));
    }

    private List<MapTileTopologyEdgeDto> limitEdges(List<MapTileTopologyEdgeDto> edges, int limit) {
        if (edges.size() <= limit) {
            return edges;
        }
        return new ArrayList<MapTileTopologyEdgeDto>(edges.subList(0, limit));
    }

    private HistoryMapNodeResponse toNodeResponse(MapTileTopologyNodeDto nodeDto, boolean primary) {
        HistoryMapNodeResponse response = new HistoryMapNodeResponse();
        response.setNodeId(nodeDto.getNodeId());
        response.setCallsign(nodeDto.getCallsign());
        response.setLocation(nodeDto.getLocation());
        response.setCountry(nodeDto.getCountry());
        response.setConnections(nodeDto.getConnections());
        response.setLongitude(nodeDto.getLongitude());
        response.setLatitude(nodeDto.getLatitude());
        response.setPrimary(primary);
        return response;
    }

    private HistoryMapEdgeResponse toEdgeResponse(MapTileTopologyEdgeDto edgeDto) {
        HistoryMapEdgeResponse response = new HistoryMapEdgeResponse();
        response.setSourceNodeId(edgeDto.getSourceNodeId());
        response.setTargetNodeId(edgeDto.getTargetNodeId());
        response.setSourceLng(edgeDto.getSourceLng());
        response.setSourceLat(edgeDto.getSourceLat());
        response.setTargetLng(edgeDto.getTargetLng());
        response.setTargetLat(edgeDto.getTargetLat());
        response.setStatus(edgeDto.getStatus());
        response.setDirection(edgeDto.getDirection());
        response.setActive(edgeDto.getActive());
        return response;
    }

    private HistoryMapTopNodeResponse toTopNodeResponse(MapTileTopologyAdjacencyItemDto itemDto) {
        MapTileTopologyNodeDto nodeDto = itemDto == null ? null : itemDto.getNode();
        HistoryMapTopNodeResponse response = new HistoryMapTopNodeResponse();
        if (nodeDto == null) {
            return response;
        }

        response.setNodeId(nodeDto.getNodeId());
        response.setCallsign(nodeDto.getCallsign());
        response.setName(nodeDto.getLocation());
        response.setCountry(nodeDto.getCountry());
        response.setConnections(nodeDto.getConnections() == null ? 0 : nodeDto.getConnections());
        return response;
    }

    private int resolveViewportLimit(int zoom, Integer limit) {
        int thresholdLimit;
        if (zoom < VIEWPORT_SUMMARY_ZOOM) {
            return 0;
        }
        if (zoom < VIEWPORT_DETAIL_ZOOM) {
            thresholdLimit = SUMMARY_EDGE_LIMIT;
        } else {
            thresholdLimit = DETAIL_EDGE_LIMIT;
        }

        if (limit == null || limit <= 0) {
            return thresholdLimit;
        }
        return Math.min(limit, thresholdLimit);
    }

    private void incrementDegree(Map<String, Integer> degreeMap, String nodeId) {
        if (nodeId == null || nodeId.trim().isEmpty()) {
            return;
        }
        degreeMap.put(nodeId, getDegree(degreeMap, nodeId) + 1);
    }

    private int getDegree(Map<String, Integer> degreeMap, String nodeId) {
        Integer degree = degreeMap.get(nodeId);
        return degree == null ? 0 : degree;
    }

    private LocalDate parseDate(String date) {
        if (date == null || date.trim().isEmpty()) {
            return LocalDate.now();
        }
        try {
            return LocalDate.parse(date, DATE_FORMATTER);
        } catch (Exception ex) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "date 格式必须为 yyyy-MM-dd");
        }
    }

    private void validateBatchNo(String batchNo) {
        if (batchNo == null || !batchNo.matches("\\d{10}")) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "batchNo 格式必须为 yyyyMMddHH");
        }
    }

    private void validateBounds(Double west, Double south, Double east, Double north) {
        if (west == null || south == null || east == null || north == null) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "bbox 参数不能为空");
        }
        if (west > east || south > north) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "bbox 范围不合法");
        }
    }
}
