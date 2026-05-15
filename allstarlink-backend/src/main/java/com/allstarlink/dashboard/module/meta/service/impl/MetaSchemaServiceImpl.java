package com.allstarlink.dashboard.module.meta.service.impl;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaFieldMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaSchemaMapper;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaTableMapper;
import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaSaveRequest;
import com.allstarlink.dashboard.module.meta.model.response.MetaSchemaResponse;
import com.allstarlink.dashboard.module.meta.service.MetaSchemaService;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricMapper;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

/**
 * 元数据源服务实现。
 *
 * @author Melody
 */
@Service
public class MetaSchemaServiceImpl implements MetaSchemaService {

    private final MetaSchemaMapper metaSchemaMapper;

    private final MetaTableMapper metaTableMapper;

    private final MetaFieldMapper metaFieldMapper;

    private final MetricMapper metricMapper;

    private final ObjectMapper objectMapper;

    public MetaSchemaServiceImpl(MetaSchemaMapper metaSchemaMapper,
                                 MetaTableMapper metaTableMapper,
                                 MetaFieldMapper metaFieldMapper,
                                 MetricMapper metricMapper,
                                 ObjectMapper objectMapper) {
        this.metaSchemaMapper = metaSchemaMapper;
        this.metaTableMapper = metaTableMapper;
        this.metaFieldMapper = metaFieldMapper;
        this.metricMapper = metricMapper;
        this.objectMapper = objectMapper;
    }

    @Override
    public PageResponse<MetaSchemaResponse> list(MetaSchemaPageRequest request) {
        // 1. 先统计符合条件的数据源总数，避免无数据时继续执行明细查询。
        long total = metaSchemaMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页记录，并统一转换成前端直接可展示的响应对象。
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
        MetaSchemaDO schema = requireSchema(id);

        // 2. 再将实体转换为响应对象，屏蔽底层配置存储细节。
        return toResponse(schema);
    }

    @Override
    public Long create(MetaSchemaSaveRequest request) {
        // 1. 先校验名称唯一性与连接配置完整性，避免写入冲突或脏数据。
        validateSaveRequest(request, null);

        // 2. 再构建持久化对象并写入主库，默认同步状态留空等待首次同步。
        MetaSchemaDO schema = buildSchemaDO(null, request);
        schema.setSyncStatus(null);
        schema.setSyncMessage(null);
        schema.setSyncTime(null);
        metaSchemaMapper.insert(schema);
        return schema.getId();
    }

    @Override
    public void update(Long id, MetaSchemaSaveRequest request) {
        // 1. 先校验目标数据源存在，再做名称冲突与配置合法性检查。
        requireSchema(id);
        validateSaveRequest(request, id);

        // 2. 再构建更新对象并落库，保持最近同步结果字段不被人工修改覆盖。
        MetaSchemaDO schema = buildSchemaDO(id, request);
        metaSchemaMapper.updateById(schema);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void delete(Long id) {
        // 1. 先确认目标数据源存在，并校验是否仍被启用中的指标引用。
        requireSchema(id);
        if (metricMapper.countActiveBySchemaId(id) > 0L) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "当前数据源已被指标引用，暂不允许删除");
        }

        // 2. 再逻辑删除该数据源下的元数据表和字段，保留历史同步痕迹兼容旧逻辑。
        LocalDateTime now = LocalDateTime.now();
        List<MetaTableDO> tables = metaTableMapper.selectBySchemaId(id);
        for (MetaTableDO table : tables) {
            metaTableMapper.logicDeleteById(table.getId(), now);
            metaFieldMapper.markDeletedByTableId(table.getId(), now);
        }

        // 3. 最后删除数据源主记录，避免产生孤立的可用数据源入口。
        metaSchemaMapper.deleteById(id);
    }

    private void validateSaveRequest(MetaSchemaSaveRequest request, Long currentId) {
        // 1. 先校验基础配置字段，保证后续序列化与 JDBC 连接构造有足够信息。
        if (request.getSchemaConfig() == null) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源连接配置不能为空");
        }
        if (StrUtil.isBlank(request.getSchemaConfig().getHost())) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源 host 不能为空");
        }
        if (request.getSchemaConfig().getPort() == null) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源 port 不能为空");
        }
        if (StrUtil.isBlank(request.getSchemaConfig().getUsername())) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源用户名不能为空");
        }
        if (StrUtil.isBlank(request.getSchemaConfig().getDatabaseName())) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源 databaseName 不能为空");
        }

        // 2. 再校验名称唯一性，避免多个元数据源共用同一逻辑标识。
        MetaSchemaDO existed = metaSchemaMapper.selectByName(request.getName().trim());
        if (existed != null && (currentId == null || !existed.getId().equals(currentId))) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源名称已存在: " + request.getName());
        }
    }

    private MetaSchemaDO requireSchema(Long id) {
        MetaSchemaDO schema = metaSchemaMapper.selectById(id);
        if (schema == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "Meta schema not found: id=" + id);
        }
        return schema;
    }

    private MetaSchemaDO buildSchemaDO(Long id, MetaSchemaSaveRequest request) {
        // 1. 先将请求字段统一收敛为持久化对象，避免控制层拼接数据库字段。
        MetaSchemaDO schema = new MetaSchemaDO();
        schema.setId(id);
        schema.setName(request.getName().trim());
        schema.setNameZh(StrUtil.blankToDefault(StrUtil.trim(request.getNameZh()), request.getName().trim()));
        schema.setEngine(request.getEngine().trim().toUpperCase());
        schema.setStatus(request.getStatus());

        // 2. 再序列化连接配置 JSON，保持数据库中 conf 字段结构稳定。
        try {
            schema.setConf(objectMapper.writeValueAsString(request.getSchemaConfig()));
        } catch (JsonProcessingException exception) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "数据源连接配置序列化失败");
        }
        return schema;
    }

    private MetaSchemaResponse toResponse(MetaSchemaDO schema) {
        // 1. 先解析数据库中的连接配置 JSON，转换成前端易用的结构对象。
        MetaSchemaConfigDto metaSchemaConfigDto;
        try {
            metaSchemaConfigDto = objectMapper.readValue(schema.getConf(), MetaSchemaConfigDto.class);
        } catch (Exception exception) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "元数据源配置解析失败: id=" + schema.getId());
        }

        // 2. 再映射基础字段与同步状态字段，保持详情和列表结构一致。
        MetaSchemaResponse response = new MetaSchemaResponse();
        response.setId(schema.getId());
        response.setName(schema.getName());
        response.setNameZh(schema.getNameZh());
        response.setEngine(schema.getEngine());
        response.setStatus(schema.getStatus());
        response.setSchemaConfig(metaSchemaConfigDto);
        response.setSyncTime(schema.getSyncTime());
        response.setSyncStatus(schema.getSyncStatus());
        response.setSyncMessage(schema.getSyncMessage());
        response.setCreateTime(schema.getCreateTime());
        response.setUpdateTime(schema.getUpdateTime());
        return response;
    }
}
