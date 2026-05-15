package com.allstarlink.dashboard.module.dashboard.service.impl;

import cn.hutool.json.JSONUtil;
import com.allstarlink.dashboard.framework.convention.PageResponse;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dashboard.dao.mapper.DashboardMapper;
import com.allstarlink.dashboard.module.dashboard.model.entity.DashboardDO;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardPageRequest;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardSaveRequest;
import com.allstarlink.dashboard.module.dashboard.model.response.DashboardDetailResponse;
import com.allstarlink.dashboard.module.dashboard.model.response.DashboardListItemResponse;
import com.allstarlink.dashboard.module.dashboard.service.DashboardService;
import com.allstarlink.dashboard.module.dashboard.support.DashboardErrorCode;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

/**
 * 指标看板服务实现。
 *
 * @author Melody
 */
@Service
public class DashboardServiceImpl implements DashboardService {

    private final DashboardMapper dashboardMapper;

    public DashboardServiceImpl(DashboardMapper dashboardMapper) {
        this.dashboardMapper = dashboardMapper;
    }

    @Override
    public PageResponse<DashboardListItemResponse> list(DashboardPageRequest request) {
        // 1. 先统计符合条件的看板数量，避免无数据时继续执行明细查询。
        long total = dashboardMapper.countByRequest(request);
        if (total <= 0L) {
            return PageResponse.empty(request.getPageNo(), request.getPageSize());
        }

        // 2. 再查询当前页数据，并统一转换为列表响应对象。
        List<DashboardListItemResponse> records = dashboardMapper.selectPageByRequest(request).stream()
                .map(this::toListItemResponse)
                .collect(Collectors.toList());

        // 3. 最后组装分页结果，保持接口输出结构统一。
        PageResponse<DashboardListItemResponse> response = new PageResponse<>();
        response.setPageNo(request.getPageNo());
        response.setPageSize(request.getPageSize());
        response.setTotal(total);
        response.setRecords(records);
        return response;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(DashboardSaveRequest request) {
        // 1. 构建看板实体，设置默认值。
        DashboardDO dashboard = new DashboardDO();
        dashboard.setTitle(request.getTitle());
        dashboard.setDescription(request.getDescription());
        dashboard.setDashbordConf(request.getDashbordConf());
        // 默认看板规则：第一个创建的为默认看板
        dashboard.setDefaultFlag(request.getDefaultFlag() != null ? request.getDefaultFlag() : 0);

        // 2. 如果是设为默认看板，先清除其他默认标识。
        if (dashboard.getDefaultFlag() != null && dashboard.getDefaultFlag() == 1) {
            dashboardMapper.clearDefaultFlag();
        }

        // 3. 执行新增并返回主键。
        dashboardMapper.insert(dashboard);
        return (long) dashboard.getId();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void update(Integer id, DashboardSaveRequest request) {
        // 1. 先校验看板是否存在。
        requireDashboard(id);

        // 2. 如果是设为默认看板，先清除其他默认标识。
        if (request.getDefaultFlag() != null && request.getDefaultFlag() == 1) {
            dashboardMapper.clearDefaultFlag();
        }

        // 3. 执行更新。
        DashboardDO dashboard = new DashboardDO();
        dashboard.setId(id);
        dashboard.setTitle(request.getTitle());
        dashboard.setDescription(request.getDescription());
        dashboard.setDashbordConf(request.getDashbordConf());
        dashboard.setDefaultFlag(request.getDefaultFlag() != null ? request.getDefaultFlag() : 0);
        dashboardMapper.updateById(dashboard);
    }

    @Override
    public DashboardDetailResponse detail(Integer id) {
        // 1. 先查询看板定义，统一处理不存在场景。
        DashboardDO dashboard = requireDashboard(id);

        // 2. 再将 JSON 字段还原为结构化响应对象。
        return toDetailResponse(dashboard);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void delete(Integer id) {
        // 1. 先校验看板是否存在，避免重复删除无效数据。
        requireDashboard(id);

        // 2. 再执行硬删除。
        dashboardMapper.deleteById(id);
    }

    @Override
    public DashboardDetailResponse getDefault() {
        // 1. 优先查询明确标记为默认的看板。
        DashboardDO defaultDashboard = dashboardMapper.selectByDefaultFlag();
        if (defaultDashboard != null) {
            return toDetailResponse(defaultDashboard);
        }

        // 2. 无默认看板时，返回最近一次更新的看板。
        DashboardDO latestDashboard = dashboardMapper.selectLatestOrderByUpdateTime();
        if (latestDashboard != null) {
            return toDetailResponse(latestDashboard);
        }

        // 3. 确实没有看板时返回 null。
        return null;
    }

    private DashboardDO requireDashboard(Integer id) {
        DashboardDO dashboard = dashboardMapper.selectById(id);
        if (dashboard == null) {
            throw new BusinessException(DashboardErrorCode.DASHBOARD_NOT_FOUND,
                    "dashboard not found: " + id);
        }
        return dashboard;
    }

    private DashboardListItemResponse toListItemResponse(DashboardDO dashboard) {
        DashboardListItemResponse response = new DashboardListItemResponse();
        response.setId(dashboard.getId());
        response.setTitle(dashboard.getTitle());
        response.setDescription(dashboard.getDescription());
        response.setDefaultFlag(dashboard.getDefaultFlag());
        response.setDashbordConf(dashboard.getDashbordConf());
        response.setCreateTime(dashboard.getCreateTime());
        response.setUpdateTime(dashboard.getUpdateTime());
        return response;
    }

    private DashboardDetailResponse toDetailResponse(DashboardDO dashboard) {
        DashboardDetailResponse response = new DashboardDetailResponse();
        response.setId(dashboard.getId());
        response.setTitle(dashboard.getTitle());
        response.setDescription(dashboard.getDescription());
        // 解析 JSON 字符串为 Object，以便前端直接使用
        if (dashboard.getDashbordConf() != null && !dashboard.getDashbordConf().isEmpty()) {
            response.setDashbordConf(JSONUtil.parse(dashboard.getDashbordConf()));
        } else {
            response.setDashbordConf(null);
        }
        response.setDefaultFlag(dashboard.getDefaultFlag());
        response.setCreatorId(dashboard.getCreatorId());
        response.setCreateTime(dashboard.getCreateTime());
        response.setUpdateTime(dashboard.getUpdateTime());
        return response;
    }
}