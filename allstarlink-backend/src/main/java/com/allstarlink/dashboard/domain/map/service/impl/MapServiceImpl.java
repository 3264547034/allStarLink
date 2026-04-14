package com.allstarlink.dashboard.domain.map.service.impl;

import com.allstarlink.dashboard.domain.map.model.request.MapBoundsRequest;
import com.allstarlink.dashboard.domain.map.model.response.MapBoundsResponse;
import com.allstarlink.dashboard.domain.map.service.MapService;
import org.springframework.stereotype.Service;

@Service
public class MapServiceImpl implements MapService {

    @Override
    public MapBoundsResponse queryBounds(MapBoundsRequest request) {
        MapBoundsResponse response = new MapBoundsResponse();
        response.setDegraded(false);
        response.setMessage("Map aggregation endpoint is scaffolded. Storage integration is pending.");
        return response;
    }
}
