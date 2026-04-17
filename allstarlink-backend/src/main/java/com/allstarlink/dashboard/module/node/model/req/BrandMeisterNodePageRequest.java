package com.allstarlink.dashboard.module.node.model.req;

import lombok.Data;
import lombok.EqualsAndHashCode;

/**
 * BrandMeister 节点分页查询请求。
 */
@Data
@EqualsAndHashCode(callSuper = true)
public class BrandMeisterNodePageRequest extends BaseNodePageRequest {

    private Integer deviceType;

    private Boolean online;

    private Integer masterId;
}
