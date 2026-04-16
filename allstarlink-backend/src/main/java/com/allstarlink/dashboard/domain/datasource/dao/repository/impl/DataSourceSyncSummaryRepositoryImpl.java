package com.allstarlink.dashboard.domain.datasource.dao.repository.impl;

import com.allstarlink.dashboard.domain.datasource.dao.entity.DataSourceSyncSummaryDO;
import com.allstarlink.dashboard.domain.datasource.dao.mapper.DataSourceSyncSummaryMapper;
import com.allstarlink.dashboard.domain.datasource.dao.repository.DataSourceSyncSummaryRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
@RequiredArgsConstructor
public class DataSourceSyncSummaryRepositoryImpl implements DataSourceSyncSummaryRepository {

    private final DataSourceSyncSummaryMapper mapper;

    @Override
    public List<DataSourceSyncSummaryDO> findAll() {
        return mapper.selectAll();
    }
}
