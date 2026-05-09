package com.allstarlink.dashboard.module.node.model.response;

/**
 * 节点详细信息基础接口。
 * 所有数据源的节点详情响应都需实现此接口。
 */
public interface NodeDetailInfo {

    /**
     * 获取节点 ID。
     *
     * @return 节点 ID
     */
    String getNodeId();

    /**
     * 获取节点类型。
     *
     * @return 节点类型（allstarlink/aredn/brandmeister-device/brandmeister-talkgroup）
     */
    String getNodeType();
}
