package com.allstarlink.dashboard.module.map.service.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapEdgeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapSubgraphResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTopNodeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;
import com.allstarlink.dashboard.module.map.service.HistoryMapService;
import com.allstarlink.dashboard.module.map.support.HistoryMapBatchStatusService;
import com.allstarlink.dashboard.module.map.support.HistoryMapTopologyCacheReader;
import com.allstarlink.dashboard.module.map.support.MapSourceStrategy;
import com.allstarlink.dashboard.module.map.support.MapSourceStrategyRegistry;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyItemDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgeDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgesCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyNodeDto;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Set;
import java.util.HashSet;
import java.util.stream.Collectors;

/**
 * 历史地图服务实现。
 */
@Service
@RequiredArgsConstructor
public class HistoryMapServiceImpl implements HistoryMapService {

    private static final String SUBGRAPH_MODE_N_HOP = "N_HOP";

    private static final String SUBGRAPH_MODE_CONNECTED_NETWORK = "CONNECTED_NETWORK";

    private static final int VIEWPORT_SUMMARY_ZOOM = 5;

    private static final int VIEWPORT_DETAIL_ZOOM = 8;

    private static final int SUMMARY_EDGE_LIMIT = 200;

    private static final int DETAIL_EDGE_LIMIT = 800;

    private final HistoryMapTopologyCacheReader historyMapTopologyCacheReader;

    private final MapSourceStrategyRegistry mapSourceStrategyRegistry;

    private final HistoryMapBatchStatusService historyMapBatchStatusService;

    @Override
    public HistoryMapBatchListResponse listBatches(String source, String date) {
        // 1. 历史地图批次状态统一按近 30 天返回，date 参数仅作为兼容保留。
        // 2. 批次是否有数据由 Neo4j 判定，是否已生成由本地缓存文件判定。
        // 3. 查询结果优先走 Redis 缓存，避免前端频繁刷新时重复扫描数据源。
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        return historyMapBatchStatusService.listRecentBatchStatuses(sourceEnum);
    }

    @Override
    public HistoryMapTileMetaResponse getTileMeta(String source, String batchNo) {
        MapSourceStrategy sourceStrategy = mapSourceStrategyRegistry.getRequiredStrategy(source);
        validateBatchNo(batchNo);

        HistoryMapTileMetaResponse response = new HistoryMapTileMetaResponse();
        response.setBatchNo(batchNo);
        response.setTileSetVersion(batchNo);
        response.setTileUrl(sourceStrategy.buildTileUrl(batchNo));
        response.setLayerName(sourceStrategy.getLayerName());
        response.setMinZoom(sourceStrategy.getMinZoom());
        response.setMaxZoom(sourceStrategy.getMaxZoom());

        List<Double> center = new ArrayList<Double>(2);
        center.add(sourceStrategy.getDefaultCenterLng());
        center.add(sourceStrategy.getDefaultCenterLat());
        response.setDefaultCenter(center);
        response.setDefaultZoom(sourceStrategy.getDefaultZoom());
        return response;
    }

    @Override
    public HistoryMapSubgraphResponse getSubgraphByNode(String source, String batchNo, String nodeId, Integer hop) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        validateBatchNo(batchNo);
        validateNodeId(nodeId);
        validateHop(hop);

        // 1. 先读取当前批次的邻接缓存，保证 N-hop 遍历和地图快照口径一致。
        // 2. 再从目标节点开始按层做 BFS，只扩展到指定 hop 为止。
        // 3. 最后把遍历结果映射成统一的子图响应，供前端直接复用渲染。
        MapTileTopologyAdjacencyCacheDto cacheDto = historyMapTopologyCacheReader.readAdjacencyCache(sourceEnum, batchNo);
        return buildSubgraphResponse(cacheDto, batchNo, nodeId, hop, false);
    }

    @Override
    public HistoryMapSubgraphResponse getNetworkByNode(String source, String batchNo, String nodeId) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        validateBatchNo(batchNo);
        validateNodeId(nodeId);

        // 1. 先读取当前批次的邻接缓存，确保整网遍历复用已有拓扑快照。
        // 2. 再从目标节点开始做全量 BFS，直到当前连通分量不再出现新节点。
        // 3. 最后按统一响应结构返回整张连通网络，便于前端复用同一套渲染逻辑。
        MapTileTopologyAdjacencyCacheDto cacheDto = historyMapTopologyCacheReader.readAdjacencyCache(sourceEnum, batchNo);
        return buildSubgraphResponse(cacheDto, batchNo, nodeId, null, true);
    }

    @Override
    public HistoryMapViewportEdgesResponse getAllEdges(String source, String batchNo) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        validateBatchNo(batchNo);

        // 1. 直接读取当前批次的全量边缓存，避免全图拓扑查询继续回源。
        // 2. 再统一过滤缺失经纬度的边，保证前端收到后即可直接绘制。
        // 3. 该接口不做截断，明确返回当前批次缓存中的完整边集合。
        MapTileTopologyEdgesCacheDto cacheDto = historyMapTopologyCacheReader.readEdgesCache(sourceEnum, batchNo);
        List<MapTileTopologyEdgeDto> cachedEdges = cacheDto.getEdges() == null
                ? Collections.<MapTileTopologyEdgeDto>emptyList()
                : cacheDto.getEdges();

        List<HistoryMapEdgeResponse> edgeResponses = cachedEdges.stream()
                .filter(this::hasEdgeCoordinates)
                .map(this::toEdgeResponse)
                .collect(Collectors.toList());

        HistoryMapViewportEdgesResponse response = new HistoryMapViewportEdgesResponse();
        response.setBatchNo(batchNo);
        response.setZoom(null);
        response.setLimit(edgeResponses.size());
        response.setTruncated(false);
        response.setDegraded(false);
        response.setEdges(edgeResponses);
        return response;
    }

    @Override
    public HistoryMapTopNodeListResponse getTopConnectedNodes(String source, String batchNo, Integer limit) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        validateBatchNo(batchNo);

        int resolvedLimit = limit == null || limit <= 0 ? 20 : Math.min(limit, 100);
        MapTileTopologyAdjacencyCacheDto cacheDto = historyMapTopologyCacheReader.readAdjacencyCache(sourceEnum, batchNo);

        // 1. 先读取当前批次的邻接缓存，避免表格查询再次回源数据仓库。
        // 2. 再按节点连接数倒序排序，取出当前批次最活跃的前 N 个节点。
        // 3. 最后统一映射成表格响应对象，供前端直接展示和定位。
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
    public HistoryMapViewportEdgesResponse getEdgesByViewport(String source,
                                                              String batchNo,
                                                              Double west,
                                                              Double south,
                                                              Double east,
                                                              Double north,
                                                              Integer zoom,
                                                              Integer limit) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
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

        MapTileTopologyEdgesCacheDto cacheDto = historyMapTopologyCacheReader.readEdgesCache(sourceEnum, batchNo);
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

    private HistoryMapSubgraphResponse buildSubgraphResponse(MapTileTopologyAdjacencyCacheDto cacheDto,
                                                             String batchNo,
                                                             String nodeId,
                                                             Integer hop,
                                                             boolean wholeNetwork) {
        Map<String, MapTileTopologyAdjacencyItemDto> adjacencyMap = cacheDto.getNodes();
        MapTileTopologyAdjacencyItemDto rootItem = adjacencyMap == null ? null : adjacencyMap.get(nodeId);
        if (adjacencyMap == null || adjacencyMap.isEmpty() || rootItem == null || rootItem.getNode() == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "指定节点在拓扑缓存中不存在");
        }

        Map<String, Integer> depthMap = new HashMap<String, Integer>();
        Map<String, MapTileTopologyNodeDto> visitedNodeMap = new LinkedHashMap<String, MapTileTopologyNodeDto>();
        Map<String, MapTileTopologyEdgeDto> collectedEdgeMap = new LinkedHashMap<String, MapTileTopologyEdgeDto>();
        Queue<String> queue = new ArrayDeque<String>();

        // 1. 先把根节点放入队列和深度表，作为子图遍历的起点。
        // 2. 再按层弹出节点，逐步收集节点与边，并按模式决定是否继续扩展。
        // 3. 边使用无向唯一键去重，避免邻接缓存双向展开后出现重复渲染。
        queue.offer(nodeId);
        depthMap.put(nodeId, 0);
        while (!queue.isEmpty()) {
            String currentNodeId = queue.poll();
            MapTileTopologyAdjacencyItemDto currentItem = adjacencyMap.get(currentNodeId);
            if (currentItem == null || currentItem.getNode() == null) {
                continue;
            }

            visitedNodeMap.put(currentNodeId, currentItem.getNode());
            int currentDepth = depthMap.get(currentNodeId);

            List<MapTileTopologyEdgeDto> currentEdges = currentItem.getEdges() == null
                    ? Collections.<MapTileTopologyEdgeDto>emptyList()
                    : currentItem.getEdges();
            for (MapTileTopologyEdgeDto edgeDto : currentEdges) {
                if (!hasEdgeCoordinates(edgeDto)) {
                    continue;
                }
                collectedEdgeMap.put(buildUndirectedEdgeKey(edgeDto.getSourceNodeId(), edgeDto.getTargetNodeId()), edgeDto);
            }

            if (!wholeNetwork && currentDepth >= hop) {
                continue;
            }

            List<MapTileTopologyNodeDto> neighbors = currentItem.getNeighbors() == null
                    ? Collections.<MapTileTopologyNodeDto>emptyList()
                    : currentItem.getNeighbors();
            for (MapTileTopologyNodeDto neighbor : neighbors) {
                if (neighbor == null || neighbor.getNodeId() == null || depthMap.containsKey(neighbor.getNodeId())) {
                    continue;
                }

                depthMap.put(neighbor.getNodeId(), currentDepth + 1);
                queue.offer(neighbor.getNodeId());
            }
        }

        Set<String> allowedNodeIds = new HashSet<String>(visitedNodeMap.keySet());

        List<HistoryMapNodeResponse> nodeResponses = new ArrayList<HistoryMapNodeResponse>(visitedNodeMap.size());
        for (Map.Entry<String, MapTileTopologyNodeDto> entry : visitedNodeMap.entrySet()) {
            nodeResponses.add(toNodeResponse(entry.getValue(), nodeId.equals(entry.getKey())));
        }

        List<HistoryMapEdgeResponse> edgeResponses = new ArrayList<HistoryMapEdgeResponse>(collectedEdgeMap.size());
        for (MapTileTopologyEdgeDto edgeDto : collectedEdgeMap.values()) {
            if (!allowedNodeIds.contains(edgeDto.getSourceNodeId()) || !allowedNodeIds.contains(edgeDto.getTargetNodeId())) {
                continue;
            }
            if (!wholeNetwork && !shouldIncludeHopEdge(edgeDto, depthMap, hop)) {
                continue;
            }
            edgeResponses.add(toEdgeResponse(edgeDto));
        }

        HistoryMapSubgraphResponse response = new HistoryMapSubgraphResponse();
        response.setBatchNo(batchNo);
        response.setNodeId(nodeId);
        response.setMode(wholeNetwork ? SUBGRAPH_MODE_CONNECTED_NETWORK : SUBGRAPH_MODE_N_HOP);
        response.setHop(wholeNetwork ? null : hop);
        response.setNodes(nodeResponses);
        response.setEdges(edgeResponses);
        return response;
    }

    /**
     * 按 N-hop 语义判断边是否应该纳入子图。
     *
     * @param edgeDto 拓扑边缓存对象
     * @param depthMap 节点深度映射
     * @param hop N-hop 级别
     * @return 是否纳入当前子图
     */
    private boolean shouldIncludeHopEdge(MapTileTopologyEdgeDto edgeDto, Map<String, Integer> depthMap, Integer hop) {
        // 1. 先读取边两端节点的 BFS 深度，缺失任一端时直接排除。
        // 2. 再要求两端节点都落在当前 hop 范围内，避免把更外层节点的边混入结果。
        // 3. 最后要求边至少有一端来自“可继续扩展的前沿层”，从而保证 hop=1 只保留中心节点到一跳邻居的星型连线。
        Integer sourceDepth = depthMap.get(edgeDto.getSourceNodeId());
        Integer targetDepth = depthMap.get(edgeDto.getTargetNodeId());
        if (sourceDepth == null || targetDepth == null) {
            return false;
        }
        if (sourceDepth > hop || targetDepth > hop) {
            return false;
        }

        int minDepth = Math.min(sourceDepth, targetDepth);
        return minDepth < hop;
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

    /**
     * 判断边是否具备完整坐标信息。
     *
     * @param item 拓扑边
     * @return 是否可用于地图渲染
     */
    private boolean hasEdgeCoordinates(MapTileTopologyEdgeDto item) {
        return item != null
                && item.getSourceLng() != null
                && item.getSourceLat() != null
                && item.getTargetLng() != null
                && item.getTargetLat() != null;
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

    private HistoryMapNodeResponse toNodeResponse(MapTileTopologyNodeDto nodeDto, boolean primary) {
        HistoryMapNodeResponse response = new HistoryMapNodeResponse();
        response.setNodeId(nodeDto.getNodeId());
        response.setBmDeviceType(nodeDto.getBmDeviceType());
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
        response.setBmDeviceType(nodeDto.getBmDeviceType());
        response.setCallsign(nodeDto.getCallsign());
        response.setName(nodeDto.getLocation());
        response.setCountry(nodeDto.getCountry());
        response.setConnections(nodeDto.getConnections() == null ? 0 : nodeDto.getConnections());
        return response;
    }

    private String buildUndirectedEdgeKey(String sourceNodeId, String targetNodeId) {
        String left = sourceNodeId == null ? "" : sourceNodeId;
        String right = targetNodeId == null ? "" : targetNodeId;
        if (left.compareTo(right) <= 0) {
            return left + "->" + right;
        }
        return right + "->" + left;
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

    private void validateBatchNo(String batchNo) {
        if (batchNo == null || !batchNo.matches("\\d{10}")) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "batchNo 格式必须为 yyyyMMddHH");
        }
    }

    private void validateNodeId(String nodeId) {
        if (nodeId == null || nodeId.trim().isEmpty()) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "nodeId 不能为空");
        }
    }

    private void validateHop(Integer hop) {
        if (hop == null || hop <= 0) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "hop 必须为大于 0 的整数");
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
