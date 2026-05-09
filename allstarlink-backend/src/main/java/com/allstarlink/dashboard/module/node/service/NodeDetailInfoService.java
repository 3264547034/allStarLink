package com.allstarlink.dashboard.module.node.service;

import com.allstarlink.dashboard.module.node.model.response.NodeDetailInfo;

/**
 * 节点详细信息服务。
 */
public interface NodeDetailInfoService {

    /**
     * 根据数据源和节点 ID 查询节点详细信息。
     *
     * @param source 数据源（allstarlink/aredn/brandmeister）
     * @param nodeId 节点 ID
     * @return 节点详细信息
     */
    NodeDetailInfo getNodeDetailInfo(String source, String nodeId);
}
