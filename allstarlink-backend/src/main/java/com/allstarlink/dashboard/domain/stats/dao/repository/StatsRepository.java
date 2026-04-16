package com.allstarlink.dashboard.domain.stats.dao.repository;

public interface StatsRepository {

    long countAllNodes();

    long countOnlineNodes();

    long countMappableNodes();

    long countDataSources();
}
