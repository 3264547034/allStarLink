package com.allstarlink.dashboard.module.map.service.impl;

import com.allstarlink.dashboard.module.map.converter.MapConverter;
import com.allstarlink.dashboard.module.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.module.map.dao.repository.MapQueryRepository;
import com.allstarlink.dashboard.module.map.model.request.MapBoundsRequest;
import com.allstarlink.dashboard.module.map.model.response.MapBoundsResponse;
import com.allstarlink.dashboard.module.map.service.MapService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class MapServiceImpl implements MapService {

    private static final int MAX_DETAIL_LIMIT = 2000;

    private final MapQueryRepository repository;

    private final MapConverter converter;

    @Override
    public MapBoundsResponse queryBounds(MapBoundsRequest request) {
        int limit = resolveLimit(request.getZoom());
        long totalMappable = repository.countMappableByBounds(request);
        List<MapNodeDO> nodes = repository.listNodesByBounds(request, limit);

        MapBoundsResponse response = new MapBoundsResponse();
        response.setTotalMatched(totalMappable);
        response.setTotalMappable(totalMappable);
        response.setDegraded(totalMappable > nodes.size());
        response.setMessage(response.isDegraded()
                ? "Result was limited by map protection rules."
                : "OK");
        response.setItems(nodes.stream()
                .map(converter::toPointResponse)
                .collect(Collectors.toList()));
        return response;
    }

    private int resolveLimit(Integer zoom) {
        if (zoom == null) {
            return 500;
        }
        if (zoom < 6) {
            return 200;
        }
        if (zoom < 9) {
            return 800;
        }
        return MAX_DETAIL_LIMIT;
    }
}
