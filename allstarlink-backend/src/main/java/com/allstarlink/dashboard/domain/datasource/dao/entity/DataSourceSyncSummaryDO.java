package com.allstarlink.dashboard.domain.datasource.dao.entity;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class DataSourceSyncSummaryDO {

    private String source;

    private String syncStatus;

    private LocalDateTime lastSyncTime;

    private Long totalNodes;

    private Long onlineNodes;

    private String message;
}
