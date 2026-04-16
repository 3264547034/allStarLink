package com.allstarlink.dashboard.domain.map.dao.repository;

import com.allstarlink.dashboard.domain.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.domain.map.model.request.MapBoundsRequest;

import java.util.List;

public interface MapQueryRepository {

    long countMappableByBounds(MapBoundsRequest request);

    List<MapNodeDO> listNodesByBounds(MapBoundsRequest request, int limit);
}
