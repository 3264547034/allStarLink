package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

import java.util.List;

/**
 * 历史地图批次列表响应。
 */
@Data
public class HistoryMapBatchListResponse {

    private String source;

    private String date;

    private Integer days;

    private List<HistoryMapBatchItemResponse> batches;
}
