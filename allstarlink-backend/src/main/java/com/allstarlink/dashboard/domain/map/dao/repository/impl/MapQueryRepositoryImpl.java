package com.allstarlink.dashboard.domain.map.dao.repository.impl;

import com.allstarlink.dashboard.domain.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.domain.map.dao.mapper.MapQueryMapper;
import com.allstarlink.dashboard.domain.map.dao.repository.MapQueryRepository;
import com.allstarlink.dashboard.domain.map.model.request.MapBoundsRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
@RequiredArgsConstructor
public class MapQueryRepositoryImpl implements MapQueryRepository {

    private final MapQueryMapper mapper;

    @Override
    public long countMappableByBounds(MapBoundsRequest request) {
        return mapper.countMappableByBounds(request);
    }

    @Override
    public List<MapNodeDO> listNodesByBounds(MapBoundsRequest request, int limit) {
        return mapper.selectNodesByBounds(request, limit);
    }
}
