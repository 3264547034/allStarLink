package com.allstarlink.dashboard.domain.stats.service.impl;

import com.allstarlink.dashboard.domain.stats.dao.repository.StatsRepository;
import com.allstarlink.dashboard.domain.stats.model.response.StatsOverviewResponse;
import com.allstarlink.dashboard.domain.stats.service.StatsService;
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
