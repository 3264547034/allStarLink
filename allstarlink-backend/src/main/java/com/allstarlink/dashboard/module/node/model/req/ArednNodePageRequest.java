package com.allstarlink.dashboard.module.node.model.req;

import lombok.Data;
import lombok.EqualsAndHashCode;

/**
 * AREDN 节点分页查询请求。
 */
@Data
@EqualsAndHashCode(callSuper = true)
public class ArednNodePageRequest extends BaseNodePageRequest {

    private Boolean online;

    private String rfStatus;

    private Boolean meshSupernode;
}
