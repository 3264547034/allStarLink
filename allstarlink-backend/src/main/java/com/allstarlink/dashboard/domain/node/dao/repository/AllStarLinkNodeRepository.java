package com.allstarlink.dashboard.domain.node.dao.repository;

import com.allstarlink.dashboard.domain.node.dao.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.domain.node.model.request.AllStarLinkNodePageRequest;

import java.util.List;
import java.util.Optional;

/**
 * AllStarLink 节点仓储接口。
 *
 * @author Codex
 */
public interface AllStarLinkNodeRepository {

    long countByRequest(AllStarLinkNodePageRequest request);

    List<AllStarLinkNodeDO> pageByRequest(AllStarLinkNodePageRequest request);

    Optional<AllStarLinkNodeDO> findByNodeTypeAndNodeId(String nodeType, Integer nodeId);
}
