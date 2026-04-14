package com.allstarlink.dashboard.domain.datasource.service.impl;

import com.allstarlink.dashboard.domain.datasource.converter.DataSourceConverter;
import com.allstarlink.dashboard.domain.datasource.dao.entity.DataSourceSyncSummaryDO;
import com.allstarlink.dashboard.domain.datasource.dao.repository.DataSourceSyncSummaryRepository;
import com.allstarlink.dashboard.domain.datasource.model.response.DataSourceOverviewResponse;
import com.allstarlink.dashboard.domain.datasource.service.DataSourceService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class DataSourceServiceImpl implements DataSourceService {

    private final DataSourceSyncSummaryRepository repository;

    private final DataSourceConverter converter;

    @Override
    public List<DataSourceOverviewResponse> listOverview() {
        List<DataSourceSyncSummaryDO> dataObjects = repository.findAll();
        return dataObjects.stream()
                .map(converter::toOverviewResponse)
                .collect(Collectors.toList());
    }
}
