package com.allstarlink.dashboard.module.stats.dao.repository;

public interface StatsRepository {

    long countAllNodes();

    long countOnlineNodes();

    long countMappableNodes();

    long countDataSources();
}
