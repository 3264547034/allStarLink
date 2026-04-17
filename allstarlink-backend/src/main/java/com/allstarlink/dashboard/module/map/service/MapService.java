package com.allstarlink.dashboard.module.map.service;

import com.allstarlink.dashboard.module.map.model.request.MapBoundsRequest;
import com.allstarlink.dashboard.module.map.model.response.MapBoundsResponse;

public interface MapService {

    MapBoundsResponse queryBounds(MapBoundsRequest request);
}
