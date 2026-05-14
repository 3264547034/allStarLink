package com.allstarlink.dashboard.module.meta.service.impl;

import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaTableMapper;
import com.allstarlink.dashboard.module.meta.enums.MetaStatusEnum;
import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaTablePageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaTableUpdateRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaTableResponse;
import com.allstarlink.dashboard.module.meta.service.MetaTableService;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

/**
 * 元数据表服务实现。
 *
 * @author Melody
 */
@Service
public class MetaTableServiceImpl implements MetaTableService {

    private final MetaTableMapper metaTableMapper;

    private final MetaFieldMapper metaFieldMapper;

    public MetaTableServiceImpl(MetaTableMapper metaTableMapper, MetaFieldMapper metaFieldMapper) {
        this.metaTableMapper = metaTableMapper;
        this.metaFieldMapper = metaFieldMapper;
    }

    @Override
    public PageResponse<MetaTableResponse> list(MetaTablePageRequest request) {
        // 1. 先统计符合条件的元数据表数量，避免无数据时继续查询明细。
        long total = metaTableMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页数据，并统一转换为响应对象。
        List<MetaTableResponse> records = metaTableMapper.selectPageByRequest(request).stream()
                .map(this::toResponse)
                .collect(Collectors.toList());

        // 3. 最后组装分页结果，保持输出结构一致。
        PageResponse<MetaTableResponse> response = new PageResponse<MetaTableResponse>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records);
        return response;
    }

    @Override
    public MetaTableResponse detail(Long id) {
        // 1. 先查询目标元数据表，统一处理不存在场景。
        MetaTableDO metaTable = requireMetaTable(id);

        // 2. 再转换为详情响应对象返回。
        return toResponse(metaTable);
    }

    @Override
    public void update(Long id, MetaTableUpdateRequest request) {
        // 1. 先确认目标表存在，避免更新无效主键。
        requireMetaTable(id);

        // 2. 再只更新人工允许维护的中文名、描述和启用状态，避免覆盖同步字段。
        MetaStatusEnum.validate(request.getStatus(), "meta table");
        metaTableMapper.updateEditableFields(id, request.getNameZh(), request.getDescription(), request.getStatus());
    }

    @Override
    public void delete(Long id) {
        // 1. 先确认目标表存在，避免重复删除无效记录。
        requireMetaTable(id);
        LocalDateTime now = LocalDateTime.now();

        // 2. 先逻辑删除表，再同步逻辑删除其下字段，保持元数据层级一致。
        metaTableMapper.logicDeleteById(id, now);
        metaFieldMapper.markDeletedByTableId(id, now);
    }

    private MetaTableDO requireMetaTable(Long id) {
        MetaTableDO metaTable = metaTableMapper.selectById(id);
        if (metaTable == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "Meta table not found: id=" + id);
        }
        return metaTable;
    }

    private MetaTableResponse toResponse(MetaTableDO metaTable) {
        MetaTableResponse response = new MetaTableResponse();
        response.setId(metaTable.getId());
        response.setSchemaId(metaTable.getSchemaId());
        response.setName(metaTable.getName());
        response.setNameZh(metaTable.getNameZh());
        response.setTableComment(metaTable.getTableComment());
        response.setStorageSize(metaTable.getStorageSize());
        response.setDescription(metaTable.getDescription());
        response.setStatus(metaTable.getStatus());
        response.setSyncTime(metaTable.getSyncTime());
        response.setIsDeleted(metaTable.getIsDeleted());
        response.setCreateTime(metaTable.getCreateTime());
        response.setUpdateTime(metaTable.getUpdateTime());
        return response;
    }
}
