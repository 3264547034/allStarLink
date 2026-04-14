package com.allstarlink.dashboard.domain.map.service;

import com.allstarlink.dashboard.domain.map.model.request.MapBoundsRequest;
import com.allstarlink.dashboard.domain.map.model.response.MapBoundsResponse;

public interface MapService {

    MapBoundsResponse queryBounds(MapBoundsRequest request);
}
