package com.allstarlink.dashboard.domain.node.dao.repository;

import com.allstarlink.dashboard.domain.node.dao.entity.ArednNodeDO;
import com.allstarlink.dashboard.domain.node.model.request.ArednNodePageRequest;

import java.util.List;
import java.util.Optional;

/**
 * AREDN 节点仓储接口。
 *
 * @author Codex
 */
public interface ArednNodeRepository {

    long countByRequest(ArednNodePageRequest request);

    List<ArednNodeDO> pageByRequest(ArednNodePageRequest request);

    Optional<ArednNodeDO> findByName(String name);
}
