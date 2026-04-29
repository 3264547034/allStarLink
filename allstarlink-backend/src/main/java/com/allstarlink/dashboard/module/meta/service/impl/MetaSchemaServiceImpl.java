package com.allstarlink.dashboard.module.meta.service.impl;

import cn.hutool.json.JSONUtil;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.ErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaSchemaMapper;
import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaSchemaResponse;
import com.allstarlink.dashboard.module.meta.service.MetaSchemaService;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

/**
 * 元数据源服务实现。
 *
 * @author Codex
 */
@Service
public class MetaSchemaServiceImpl implements MetaSchemaService {

    private final MetaSchemaMapper metaSchemaMapper;

    public MetaSchemaServiceImpl(MetaSchemaMapper metaSchemaMapper) {
        this.metaSchemaMapper = metaSchemaMapper;
    }

    @Override
    public PageResponse<MetaSchemaResponse> list(MetaSchemaPageRequest request) {
        // 1. 先统计符合条件的元数据源总数，避免无数据时继续执行明细查询。
        long total = metaSchemaMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页记录，并统一转换为前端可直接展示的响应对象。
        List<MetaSchemaResponse> records = metaSchemaMapper.selectPageByRequest(request).stream()
                .map(this::toResponse)
                .collect(Collectors.toList());

        // 3. 最后组装分页响应，保持与其他分页服务一致的返回结构。
        PageResponse<MetaSchemaResponse> response = new PageResponse<MetaSchemaResponse>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records);
        return response;
    }

    @Override
    public MetaSchemaResponse detail(Long id) {
        // 1. 先按主键查询元数据源，统一处理资源不存在的场景。
        MetaSchemaDO schema = metaSchemaMapper.selectById(id);
        if (schema == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "meta schema not found: " + id);
        }
        // 2. 查到后再转换为响应对象，避免控制层感知持久化对象细节。
        return toResponse(schema);
    }

    private MetaSchemaResponse toResponse(MetaSchemaDO schema) {
        // 1. 先映射元数据源基础字段，供前端展示中英文名称、引擎和状态。
        MetaSchemaResponse response = new MetaSchemaResponse();
        response.setId(schema.getId());
        response.setName(schema.getName());
        response.setNameZh(schema.getNameZh());
        response.setEngine(schema.getEngine());
        response.setStatus(schema.getStatus());
        MetaSchemaConfigDto metaSchemaConfigDto;
        try {
            metaSchemaConfigDto = new ObjectMapper().readValue(schema.getConf(), MetaSchemaConfigDto.class);
        } catch (JsonProcessingException e) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR);
        }
        response.setSchemaConfig(metaSchemaConfigDto);
        response.setSyncTime(schema.getSyncTime());
        response.setSyncStatus(schema.getSyncStatus());
        response.setSyncMessage(schema.getSyncMessage());
        response.setCreateTime(schema.getCreateTime());
        response.setUpdateTime(schema.getUpdateTime());
        // 2. 映射完成后直接返回，供列表和详情接口统一复用。
        return response;
    }
}
