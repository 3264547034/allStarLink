package com.allstarlink.dashboard.domain.node.model.request;

import lombok.Data;
import lombok.EqualsAndHashCode;

/**
 * AllStarLink 节点分页查询请求。
 */
@Data
@EqualsAndHashCode(callSuper = true)
public class AllStarLinkNodePageRequest extends BaseNodePageRequest {

    private String nodeType;

    private Boolean active;

    private Boolean bridge;
}
