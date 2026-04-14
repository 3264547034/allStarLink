package com.allstarlink.dashboard.domain.stats.service.impl;

import com.allstarlink.dashboard.domain.stats.model.response.StatsOverviewResponse;
import com.allstarlink.dashboard.domain.stats.service.StatsService;
import org.springframework.stereotype.Service;

@Service
public class StatsServiceImpl implements StatsService {

    @Override
    public StatsOverviewResponse overview() {
        StatsOverviewResponse response = new StatsOverviewResponse();
        response.setMessage("Stats overview is scaffolded. Aggregation implementation is pending.");
        return response;
    }
}
