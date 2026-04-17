package com.allstarlink.dashboard.module.map.dao.repository.impl;

import com.allstarlink.dashboard.module.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.module.map.dao.mapper.MapQueryMapper;
import com.allstarlink.dashboard.module.map.dao.repository.MapQueryRepository;
import com.allstarlink.dashboard.module.map.model.request.MapBoundsRequest;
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
