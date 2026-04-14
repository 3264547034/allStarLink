package com.allstarlink.dashboard.domain.node.dao.repository;

import com.allstarlink.dashboard.domain.node.dao.entity.NodeDO;
import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;

import java.util.List;
import java.util.Optional;

public interface NodeRepository {

    long countByRequest(NodePageRequest request);

    List<NodeDO> pageByRequest(NodePageRequest request);

    Optional<NodeDO> findBySourceAndSourceNodeId(String source, String sourceNodeId);
}
