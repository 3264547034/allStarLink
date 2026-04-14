package com.allstarlink.dashboard.domain.stats.dao.repository.impl;

import com.allstarlink.dashboard.domain.stats.dao.mapper.StatsMapper;
import com.allstarlink.dashboard.domain.stats.dao.repository.StatsRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

@Repository
@RequiredArgsConstructor
public class StatsRepositoryImpl implements StatsRepository {

    private final StatsMapper mapper;

    @Override
    public long countAllNodes() {
        return mapper.countAllNodes();
    }

    @Override
    public long countOnlineNodes() {
        return mapper.countOnlineNodes();
    }

    @Override
    public long countMappableNodes() {
        return mapper.countMappableNodes();
    }

    @Override
    public long countDataSources() {
        return mapper.countDataSources();
    }
}
