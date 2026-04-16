package com.allstarlink.dashboard.domain.datasource.model.response;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class DataSourceOverviewResponse {

    private String source;

    private String status;

    private LocalDateTime lastSyncTime;

    private Long totalNodes;

    private Long onlineNodes;

    private String message;
}
