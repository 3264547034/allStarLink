package com.allstarlink.dashboard.module.stats.service.impl;

import com.allstarlink.dashboard.module.stats.dao.repository.StatsRepository;
import com.allstarlink.dashboard.module.stats.model.response.StatsOverviewResponse;
import com.allstarlink.dashboard.module.stats.service.StatsService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class StatsServiceImpl implements StatsService {

    private final StatsRepository repository;

    @Override
    public StatsOverviewResponse overview() {
        StatsOverviewResponse response = new StatsOverviewResponse();
        response.setTotalNodes(repository.countAllNodes());
        response.setOnlineNodes(repository.countOnlineNodes());
        response.setMappableNodes(repository.countMappableNodes());
        response.setDataSourceCount(repository.countDataSources());
        return response;
    }
}
