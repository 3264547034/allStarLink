package com.allstarlink.dashboard.domain.node.dao.repository;

import com.allstarlink.dashboard.domain.node.dao.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.domain.node.model.request.BrandMeisterNodePageRequest;

import java.util.List;
import java.util.Optional;

/**
 * BrandMeister 节点仓储接口。
 *
 * @author Codex
 */
public interface BrandMeisterNodeRepository {

    long countByRequest(BrandMeisterNodePageRequest request);

    List<BrandMeisterNodeDO> pageByRequest(BrandMeisterNodePageRequest request);

    Optional<BrandMeisterNodeDO> findByDeviceTypeAndNodeId(Integer deviceType, Long nodeId);
}
