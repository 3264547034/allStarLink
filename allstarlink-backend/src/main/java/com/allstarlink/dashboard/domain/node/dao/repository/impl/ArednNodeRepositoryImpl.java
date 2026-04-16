package com.allstarlink.dashboard.domain.node.dao.repository.impl;

import com.allstarlink.dashboard.domain.node.dao.entity.ArednNodeDO;
import com.allstarlink.dashboard.domain.node.dao.mapper.ArednNodeMapper;
import com.allstarlink.dashboard.domain.node.dao.repository.ArednNodeRepository;
import com.allstarlink.dashboard.domain.node.model.request.ArednNodePageRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * AREDN 节点仓储实现。
 *
 * @author Codex
 */
@Repository
@RequiredArgsConstructor
public class ArednNodeRepositoryImpl implements ArednNodeRepository {

    private final ArednNodeMapper arednNodeMapper;

    @Override
    public long countByRequest(ArednNodePageRequest request) {
        return arednNodeMapper.countByRequest(request);
    }

    @Override
    public List<ArednNodeDO> pageByRequest(ArednNodePageRequest request) {
        return arednNodeMapper.selectPageByRequest(request);
    }

    @Override
    public Optional<ArednNodeDO> findByName(String name) {
        return Optional.ofNullable(arednNodeMapper.selectByName(name));
    }
}
