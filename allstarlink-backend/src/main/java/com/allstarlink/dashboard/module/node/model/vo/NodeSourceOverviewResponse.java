package com.allstarlink.dashboard.module.node.model.vo;

import lombok.AllArgsConstructor;
import lombok.Data;

/**
 * 数据源节点概览响应。
 *
 * <p>包含三大数据源各自的节点总数、在线节点数和在线节点率。</p>
 *
 * @author Melody
 */
@Data
@AllArgsConstructor
public class NodeSourceOverviewResponse {

    /** 数据源枚举名（ALLSTARLINK / AREDN / BRANDMEISTER） */
    private String source;

    /** 数据源中文名 */
    private String sourceZh;

    /** 总节点数 */
    private long totalNodes;

    /** 在线节点数 */
    private long onlineNodes;

    /** 在线节点率（onlineNodes / totalNodes） */
    private double onlineRate;
}
