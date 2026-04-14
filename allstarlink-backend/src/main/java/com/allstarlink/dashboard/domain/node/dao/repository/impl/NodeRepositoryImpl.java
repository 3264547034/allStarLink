package com.allstarlink.dashboard.domain.node.dao.repository.impl;

import com.allstarlink.dashboard.domain.node.dao.entity.NodeDO;
import com.allstarlink.dashboard.domain.node.dao.mapper.NodeMapper;
import com.allstarlink.dashboard.domain.node.dao.repository.NodeRepository;
import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class NodeRepositoryImpl implements NodeRepository {

    private final NodeMapper mapper;

    @Override
    public long countByRequest(NodePageRequest request) {
        return mapper.countByRequest(request);
    }

    @Override
    public List<NodeDO> pageByRequest(NodePageRequest request) {
        return mapper.selectPageByRequest(request);
    }

    @Override
    public Optional<NodeDO> findBySourceAndSourceNodeId(String source, String sourceNodeId) {
        return Optional.ofNullable(mapper.selectBySourceAndSourceNodeId(source, sourceNodeId));
    }
}
