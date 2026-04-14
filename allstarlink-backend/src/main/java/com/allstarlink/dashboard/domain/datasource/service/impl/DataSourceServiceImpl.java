package com.allstarlink.dashboard.domain.datasource.service.impl;

import com.allstarlink.dashboard.domain.datasource.model.response.DataSourceOverviewResponse;
import com.allstarlink.dashboard.domain.datasource.service.DataSourceService;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;

@Service
public class DataSourceServiceImpl implements DataSourceService {

    @Override
    public List<DataSourceOverviewResponse> listOverview() {
        List<DataSourceOverviewResponse> responses = new ArrayList<DataSourceOverviewResponse>();
        responses.add(build("ALLSTARLINK"));
        responses.add(build("AREDN"));
        responses.add(build("BRANDMEISTER"));
        return responses;
    }

    private DataSourceOverviewResponse build(String source) {
        DataSourceOverviewResponse response = new DataSourceOverviewResponse();
        response.setSource(source);
        response.setStatus("PLANNED");
        response.setMessage("Data source integration will be implemented in the next phase.");
        return response;
    }
}
