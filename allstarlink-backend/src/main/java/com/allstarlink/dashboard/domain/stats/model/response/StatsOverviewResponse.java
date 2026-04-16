package com.allstarlink.dashboard.domain.stats.model.response;

import lombok.Data;

@Data
public class StatsOverviewResponse {

    private long totalNodes;

    private long onlineNodes;

    private long mappableNodes;

    private long dataSourceCount;
}
