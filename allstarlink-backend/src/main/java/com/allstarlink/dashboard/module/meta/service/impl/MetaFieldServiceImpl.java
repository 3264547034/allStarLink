package com.allstarlink.dashboard.module.meta.service.impl;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.meta.enums.MetaStatusEnum;
import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldPageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldUpdateRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaFieldResponse;
import com.allstarlink.dashboard.module.meta.service.MetaFieldService;
import com.allstarlink.dashboard.module.meta.support.MetaFieldDataTypeResolver;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

/**
 * 元数据字段服务实现。
 *
 * @author Melody
 */
@Service
public class MetaFieldServiceImpl implements MetaFieldService {

    private final MetaFieldMapper metaFieldMapper;

    private final MetaFieldDataTypeResolver metaFieldDataTypeResolver;

    public MetaFieldServiceImpl(MetaFieldMapper metaFieldMapper,
                                MetaFieldDataTypeResolver metaFieldDataTypeResolver) {
        this.metaFieldMapper = metaFieldMapper;
        this.metaFieldDataTypeResolver = metaFieldDataTypeResolver;
    }

    @Override
    public PageResponse<MetaFieldResponse> list(MetaFieldPageRequest request) {
        // 1. 先统计符合条件的元数据字段数量，避免无数据时继续查询明细。
        long total = metaFieldMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页数据，并统一转换为响应对象。
        List<MetaFieldResponse> records = metaFieldMapper.selectPageByRequest(request).stream()
                .map(this::toResponse)
                .collect(Collectors.toList());

        // 3. 最后组装分页结果，保持输出结构一致。
        PageResponse<MetaFieldResponse> response = new PageResponse<MetaFieldResponse>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records);
        return response;
    }

    @Override
    public MetaFieldResponse detail(Long id) {
        // 1. 先查询目标元数据字段，统一处理不存在场景。
        MetaFieldDO metaField = requireMetaField(id);

        // 2. 再转换为详情响应对象返回。
        return toResponse(metaField);
    }

    @Override
    public void update(Long id, MetaFieldUpdateRequest request) {
        // 1. 先确认目标字段存在，避免更新无效主键。
        requireMetaField(id);

        // 2. 再只更新人工允许维护的中文名、描述和启用状态，避免覆盖同步字段。
        MetaStatusEnum.validate(request.getStatus(), "meta field");
        metaFieldMapper.updateEditableFields(id, request.getNameZh(), request.getDescription(), request.getStatus());
    }

    @Override
    public void delete(Long id) {
        // 1. 先确认目标字段存在，避免重复删除无效记录。
        requireMetaField(id);

        // 2. 再执行逻辑删除，保留同步历史信息。
        metaFieldMapper.logicDeleteById(id, LocalDateTime.now());
    }

    private MetaFieldDO requireMetaField(Long id) {
        MetaFieldDO metaField = metaFieldMapper.selectById(id);
        if (metaField == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "Meta field not found: id=" + id);
        }
        return metaField;
    }

    private MetaFieldResponse toResponse(MetaFieldDO metaField) {
        MetaFieldResponse response = new MetaFieldResponse();
        response.setId(metaField.getId());
        response.setTableId(metaField.getTableId());
        response.setTableName(metaField.getTableName());
        response.setName(metaField.getName());
        response.setNameZh(metaField.getNameZh());
        response.setDataType(metaField.getDataType());
        response.setMetricDataType(metaFieldDataTypeResolver.resolve(metaField.getDataType()));
        response.setColumnComment(metaField.getColumnComment());
        response.setDescription(metaField.getDescription());
        response.setStatus(metaField.getStatus());
        response.setOrdinalPosition(metaField.getOrdinalPosition());
        response.setIsNullable(metaField.getIsNullable());
        response.setColumnKey(metaField.getColumnKey());
        response.setSyncTime(metaField.getSyncTime());
        response.setIsDeleted(metaField.getIsDeleted());
        response.setCreateTime(metaField.getCreateTime());
        response.setUpdateTime(metaField.getUpdateTime());
        return response;
    }
}
