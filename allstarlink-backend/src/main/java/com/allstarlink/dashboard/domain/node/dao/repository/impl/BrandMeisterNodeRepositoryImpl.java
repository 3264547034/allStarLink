package com.allstarlink.dashboard.domain.node.dao.repository.impl;

import com.allstarlink.dashboard.domain.node.dao.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.domain.node.dao.mapper.BrandMeisterNodeMapper;
import com.allstarlink.dashboard.domain.node.dao.repository.BrandMeisterNodeRepository;
import com.allstarlink.dashboard.domain.node.model.request.BrandMeisterNodePageRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * BrandMeister 节点仓储实现。
 *
 * @author Codex
 */
@Repository
@RequiredArgsConstructor
public class BrandMeisterNodeRepositoryImpl implements BrandMeisterNodeRepository {

    private final BrandMeisterNodeMapper brandMeisterNodeMapper;

    @Override
    public long countByRequest(BrandMeisterNodePageRequest request) {
        return brandMeisterNodeMapper.countByRequest(request);
    }

    @Override
    public List<BrandMeisterNodeDO> pageByRequest(BrandMeisterNodePageRequest request) {
        return brandMeisterNodeMapper.selectPageByRequest(request);
    }

    @Override
    public Optional<BrandMeisterNodeDO> findByDeviceTypeAndNodeId(Integer deviceType, Long nodeId) {
        return Optional.ofNullable(brandMeisterNodeMapper.selectByDeviceTypeAndNodeId(deviceType, nodeId));
    }
}
