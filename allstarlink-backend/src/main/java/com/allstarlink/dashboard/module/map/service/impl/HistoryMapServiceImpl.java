package com.allstarlink.dashboard.module.map.service.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.converter.HistoryMapConverter;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.dao.mapper.HistoryMapBatchMapper;
import com.allstarlink.dashboard.module.map.dao.repository.HistoryMapGraphRepository;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchItemResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapBatchListResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeEdgesResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapNodeResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapTileMetaResponse;
import com.allstarlink.dashboard.module.map.model.response.HistoryMapViewportEdgesResponse;
import com.allstarlink.dashboard.module.map.service.HistoryMapService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 历史地图服务实现。
 *
 * <p>当前处于联调阶段，批次列表和瓦片元信息不再额外探测服务器切片是否存在，
 * 统一按数据库批次和约定 URL 返回，方便前端直接验证真实渲染链路。</p>
 */
@Service
@RequiredArgsConstructor
public class HistoryMapServiceImpl implements HistoryMapService {

    private static final DateTimeFormatter DATE_FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    private static final DateTimeFormatter DATE_KEY_FORMATTER = DateTimeFormatter.ofPattern("yyyyMMdd");

    private static final int DEFAULT_NODE_LIMIT = 100;

    private static final int DEFAULT_VIEWPORT_LIMIT = 300;

    private final HistoryMapBatchMapper historyMapBatchMapper;

    private final HistoryMapGraphRepository historyMapGraphRepository;

    private final HistoryMapConverter historyMapConverter;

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

        // 1. 先按当天点快照查询批次号，保证时间滑条只展示当前日期的小时数据。
        // 2. 联调阶段不再额外探测远端切片是否存在，避免 URL 探测误伤真实可用批次。
        // 3. 最后统一转换为前端滑条需要的 label/hasPoints/hasEdges 结构。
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

        // 1. 先按批次和节点 ID 查询一跳边，确保时间口径和首页滑条一致。
        // 2. 再查询一跳节点，并用 LinkedHashMap 去重，保证主节点排在最前面。
        // 3. 最后统一转换为前端节点+边响应结构，避免前端拼装图数据口径不一致。
        List<HistoryMapGraphEdgeDO> edgeDataObjects =
                historyMapGraphRepository.listEdgesByNode(batchNo, nodeId, resolvedLimit);
        List<HistoryMapGraphNodeDO> nodeDataObjects =
                historyMapGraphRepository.listNodesByNode(batchNo, nodeId, resolvedLimit);

        Map<String, HistoryMapNodeResponse> nodeMap = new LinkedHashMap<String, HistoryMapNodeResponse>();
        for (HistoryMapGraphNodeDO item : nodeDataObjects) {
            if (item.getNodeId() == null || nodeMap.containsKey(item.getNodeId())) {
                continue;
            }
            nodeMap.put(item.getNodeId(), historyMapConverter.toNodeResponse(item));
        }

        HistoryMapNodeEdgesResponse response = new HistoryMapNodeEdgesResponse();
        response.setBatchNo(batchNo);
        response.setNodeId(nodeId);
        response.setNodes(new ArrayList<HistoryMapNodeResponse>(nodeMap.values()));
        response.setEdges(edgeDataObjects.stream()
                .map(historyMapConverter::toEdgeResponse)
                .collect(Collectors.toList()));
        response.setDegraded(edgeDataObjects.size() >= resolvedLimit);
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

        int resolvedLimit = limit == null || limit <= 0 ? DEFAULT_VIEWPORT_LIMIT : limit;
        List<HistoryMapGraphEdgeDO> edgeDataObjects = historyMapGraphRepository.listEdgesByViewport(
                batchNo, west, south, east, north, resolvedLimit
        );

        HistoryMapViewportEdgesResponse response = new HistoryMapViewportEdgesResponse();
        response.setBatchNo(batchNo);
        response.setZoom(zoom);
        response.setLimit(resolvedLimit);
        response.setTruncated(edgeDataObjects.size() >= resolvedLimit);
        response.setDegraded(response.isTruncated());
        response.setEdges(edgeDataObjects.stream()
                .map(historyMapConverter::toEdgeResponse)
                .collect(Collectors.toList()));
        return response;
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
