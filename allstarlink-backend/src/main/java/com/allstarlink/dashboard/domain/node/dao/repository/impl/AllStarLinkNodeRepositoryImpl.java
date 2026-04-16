package com.allstarlink.dashboard.domain.node.dao.repository.impl;

import com.allstarlink.dashboard.domain.node.dao.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.domain.node.dao.mapper.AllStarLinkNodeMapper;
import com.allstarlink.dashboard.domain.node.dao.repository.AllStarLinkNodeRepository;
import com.allstarlink.dashboard.domain.node.model.request.AllStarLinkNodePageRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * AllStarLink 节点仓储实现。
 *
 * @author Codex
 */
@Repository
@RequiredArgsConstructor
public class AllStarLinkNodeRepositoryImpl implements AllStarLinkNodeRepository {

    private final AllStarLinkNodeMapper allStarLinkNodeMapper;

    @Override
    public long countByRequest(AllStarLinkNodePageRequest request) {
        return allStarLinkNodeMapper.countByRequest(request);
    }

    @Override
    public List<AllStarLinkNodeDO> pageByRequest(AllStarLinkNodePageRequest request) {
        return allStarLinkNodeMapper.selectPageByRequest(request);
    }

    @Override
    public Optional<AllStarLinkNodeDO> findByNodeTypeAndNodeId(String nodeType, Integer nodeId) {
        return Optional.ofNullable(allStarLinkNodeMapper.selectByNodeTypeAndNodeId(nodeType, nodeId));
    }
}
