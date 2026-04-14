package com.allstarlink.dashboard.domain.datasource.service;

import com.allstarlink.dashboard.domain.datasource.model.response.DataSourceOverviewResponse;

import java.util.List;

public interface DataSourceService {

    List<DataSourceOverviewResponse> listOverview();
}
