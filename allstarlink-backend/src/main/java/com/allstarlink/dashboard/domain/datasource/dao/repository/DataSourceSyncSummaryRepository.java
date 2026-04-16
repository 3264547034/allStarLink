package com.allstarlink.dashboard.domain.datasource.dao.repository;

import com.allstarlink.dashboard.domain.datasource.dao.entity.DataSourceSyncSummaryDO;

import java.util.List;

public interface DataSourceSyncSummaryRepository {

    List<DataSourceSyncSummaryDO> findAll();
}
