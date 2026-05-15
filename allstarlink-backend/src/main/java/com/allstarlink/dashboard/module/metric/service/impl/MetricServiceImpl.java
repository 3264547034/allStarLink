package com.allstarlink.dashboard.module.metric.service.impl;

import cn.hutool.core.util.ObjectUtil;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricCardMapper;
import com.allstarlink.dashboard.module.metric.dao.mapper.MetricMapper;
import com.allstarlink.dashboard.module.metric.model.dto.MetricDateConditionDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricFilterConfigDto;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSqlConfDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricPageRequest;
import com.allstarlink.dashboard.module.metric.model.request.MetricSaveRequest;
import com.allstarlink.dashboard.module.metric.model.response.MetricDetailResponse;
import com.allstarlink.dashboard.module.metric.model.response.MetricListItemResponse;
import com.allstarlink.dashboard.module.metric.service.MetricService;
import com.allstarlink.dashboard.module.metric.support.MetricDefinitionValidator;
import com.allstarlink.dashboard.module.metric.support.MetricErrorCode;
import com.allstarlink.dashboard.module.metric.support.MetricJsonCodec;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

/**
 * 指标定义服务实现。
 *
 * @author Melody
 */
@Service
public class MetricServiceImpl implements MetricService {

    private final MetricMapper metricMapper;

    private final MetricCardMapper metricCardMapper;

    private final MetricDefinitionValidator metricDefinitionValidator;

    private final MetricJsonCodec metricJsonCodec;

    public MetricServiceImpl(MetricMapper metricMapper,
                             MetricCardMapper metricCardMapper,
                             MetricDefinitionValidator metricDefinitionValidator,
                             MetricJsonCodec metricJsonCodec) {
        this.metricMapper = metricMapper;
        this.metricCardMapper = metricCardMapper;
        this.metricDefinitionValidator = metricDefinitionValidator;
        this.metricJsonCodec = metricJsonCodec;
    }

    @Override
    public PageResponse<MetricListItemResponse> list(MetricPageRequest request) {
        // 1. 先统计符合条件的指标数量，避免无数据时继续执行明细查询。
        long total = metricMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页数据，并统一转换为列表响应对象。
        List<MetricListItemResponse> records = metricMapper.selectPageByRequest(request).stream()
                .map(this::toListItemResponse)
                .collect(Collectors.toList());

        // 3. 最后组装分页结果，保持接口输出结构统一。
        PageResponse<MetricListItemResponse> response = new PageResponse<MetricListItemResponse>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records);
        return response;
    }

    @Override
    public Long create(MetricSaveRequest request) {
        // 1. 先校验指标定义，确保入库前配置完整且可执行。
        metricDefinitionValidator.validateForSave(request, null);
        MetricDO metric = buildMetricDO(null, request);

        // 2. 再执行新增并返回主键，供前端继续配置关联对象。
        metricMapper.insert(metric);
        return metric.getId();
    }

    @Override
    public void update(Long id, MetricSaveRequest request) {
        // 1. 先校验目标指标是否存在，再按更新场景执行定义校验。
        MetricDO existingMetric = requireMetric(id);
        metricDefinitionValidator.validateForSave(request, id);
        MetricDO metric = buildMetricDO(existingMetric.getId(), request);

        // 2. 再覆盖更新目标指标定义，保持新增和更新的字段落库逻辑一致。
        metricMapper.updateById(metric);
    }

    @Override
    public MetricDetailResponse detail(Long id) {
        // 1. 先查询指标定义，并统一处理不存在和已删除场景。
        MetricDO metric = requireMetric(id);

        // 2. 再将数据库中的 JSON 字段还原为结构化响应对象。
        return toDetailResponse(metric);
    }

    @Override
    public void delete(Long id) {
        // 1. 先校验指标是否存在，避免对无效主键重复删除。
        requireMetric(id);

        // 2. 再校验是否仍有未删除指标卡引用，避免留下悬挂关联。
        long activeMetricCardCount = metricCardMapper.countActiveByMetricId(id);
        if (activeMetricCardCount > 0L) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric is referenced by metric cards: " + id);
        }

        // 3. 最后执行逻辑删除，保留历史配置记录。
        metricMapper.logicDeleteById(id);
    }

    private MetricDO requireMetric(Long id) {
        MetricDO metric = metricMapper.selectById(id);
        if (metric == null || (metric.getDelFlag() != null && metric.getDelFlag().intValue() == 1)) {
            throw new BusinessException(MetricErrorCode.METRIC_NOT_FOUND, "metric not found: " + id);
        }
        return metric;
    }

    private MetricDO buildMetricDO(Long id, MetricSaveRequest request) {
        // 1. 先将请求字段统一转换为持久化对象，收敛 JSON 序列化逻辑。
        MetricDO metric = new MetricDO();
        metric.setId(id);
        metric.setName(request.getName());
        metric.setNameZh(request.getNameZh());
        metric.setSchemaId(request.getSchemaId());
        metric.setTableIds(metricJsonCodec.toJson(request.getTableIds()));
        metric.setTableName(request.getTableName());
        metric.setType(request.getType());
        metric.setSqlConf(metricJsonCodec.toJson(request.getSqlConf()));
        metric.setMeasureType(request.getMeasureType());
        metric.setParentIds(metricJsonCodec.toJson(request.getParentIds()));
        metric.setExpression(request.getExpression());
        metric.setFieldIds(metricJsonCodec.toJson(request.getFieldIds()));
        metric.setFilterConfig(metricJsonCodec.toJson(request.getFilterConfig()));
        metric.setDateCondition(Boolean.TRUE.equals(request.getHasDateCondition())
                ? metricJsonCodec.toJson(request.getDateCondition())
                : null);
        metric.setHasDateCondition(Boolean.TRUE.equals(request.getHasDateCondition()) ? 1 : 0);
        metric.setDescription(request.getDescription());
        metric.setStatus(ObjectUtil.defaultIfNull(request.getStatus(), 1));
        metric.setDelFlag(0);

        // 2. 构造完成后直接返回，由新增和更新流程复用。
        return metric;
    }

    private MetricDetailResponse toDetailResponse(MetricDO metric) {
        // 1. 先将基础标量字段映射到响应对象，保持接口语义清晰。
        MetricDetailResponse response = new MetricDetailResponse();
        response.setId(metric.getId());
        response.setName(metric.getName());
        response.setNameZh(metric.getNameZh());
        response.setSchemaId(metric.getSchemaId());
        response.setTableIds(metricJsonCodec.readLongList(metric.getTableIds()));
        response.setTableName(metric.getTableName());
        response.setType(metric.getType());
        response.setSqlConf(metricJsonCodec.readObject(metric.getSqlConf(), MetricSqlConfDto.class));
        response.setMeasureType(metric.getMeasureType());
        response.setParentIds(metricJsonCodec.readLongList(metric.getParentIds()));
        response.setExpression(metric.getExpression());
        response.setFieldIds(metricJsonCodec.readLongList(metric.getFieldIds()));
        response.setFilterConfig(metricJsonCodec.readObject(metric.getFilterConfig(), MetricFilterConfigDto.class));
        response.setDateCondition(metricJsonCodec.readObject(metric.getDateCondition(), MetricDateConditionDto.class));
        response.setHasDateCondition(metric.getHasDateCondition() != null && metric.getHasDateCondition().intValue() == 1);
        response.setDescription(metric.getDescription());
        response.setStatus(metric.getStatus());
        response.setDelFlag(metric.getDelFlag());
        response.setCreateTime(metric.getCreateTime());
        response.setUpdateTime(metric.getUpdateTime());

        // 2. 映射完成后返回给控制层输出统一结构。
        return response;
    }

    private MetricListItemResponse toListItemResponse(MetricDO metric) {
        MetricListItemResponse response = new MetricListItemResponse();
        response.setId(metric.getId());
        response.setName(metric.getName());
        response.setNameZh(metric.getNameZh());
        response.setSchemaId(metric.getSchemaId());
        response.setTableName(metric.getTableName());
        response.setType(metric.getType());
        response.setMeasureType(metric.getMeasureType());
        response.setHasDateCondition(metric.getHasDateCondition() != null && metric.getHasDateCondition().intValue() == 1);
        response.setDescription(metric.getDescription());
        response.setStatus(metric.getStatus());
        response.setCreateTime(metric.getCreateTime());
        response.setUpdateTime(metric.getUpdateTime());
        return response;
    }
}
