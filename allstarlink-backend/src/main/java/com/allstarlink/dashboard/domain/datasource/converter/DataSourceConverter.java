package com.allstarlink.dashboard.domain.datasource.converter;

import com.allstarlink.dashboard.domain.datasource.dao.entity.DataSourceSyncSummaryDO;
import com.allstarlink.dashboard.domain.datasource.model.response.DataSourceOverviewResponse;
import org.springframework.stereotype.Component;

@Component
public class DataSourceConverter {

    public DataSourceOverviewResponse toOverviewResponse(DataSourceSyncSummaryDO dataObject) {
        DataSourceOverviewResponse response = new DataSourceOverviewResponse();
        response.setSource(dataObject.getSource());
        response.setStatus(dataObject.getSyncStatus());
        response.setLastSyncTime(dataObject.getLastSyncTime());
        response.setTotalNodes(dataObject.getTotalNodes());
        response.setOnlineNodes(dataObject.getOnlineNodes());
        response.setMessage(dataObject.getMessage());
        return response;
    }
}
