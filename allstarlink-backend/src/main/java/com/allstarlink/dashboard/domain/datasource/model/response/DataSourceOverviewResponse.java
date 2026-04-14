package com.allstarlink.dashboard.domain.datasource.model.response;

import lombok.Data;

@Data
public class DataSourceOverviewResponse {

    private String source;

    private String status;

    private String message;
}
