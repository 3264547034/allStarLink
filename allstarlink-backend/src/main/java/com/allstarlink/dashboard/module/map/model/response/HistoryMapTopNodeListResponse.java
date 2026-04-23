package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

import java.util.List;

/**
 * 历史地图高连接节点列表响应。
 */
@Data
public class HistoryMapTopNodeListResponse {

    private String batchNo;

    private Integer limit;

    private List<HistoryMapTopNodeResponse> nodes;
}
