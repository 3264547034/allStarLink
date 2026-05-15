package com.allstarlink.dashboard.module.dashboard.dao.mapper;

import com.allstarlink.dashboard.module.dashboard.model.entity.DashboardDO;
import com.allstarlink.dashboard.module.dashboard.model.request.DashboardPageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/**
 * 指标看板 Mapper。
 *
 * @author Melody
 */
@Mapper
public interface DashboardMapper {

    /**
     * 根据 ID 查询看板详情。
     *
     * @param id 看板 ID
     * @return 看板实体，不存在返回 null
     */
    DashboardDO selectById(@Param("id") Integer id);

    /**
     * 统计符合条件的看板数量。
     *
     * @param request 查询条件
     * @return 数量
     */
    long countByRequest(@Param("request") DashboardPageRequest request);

    /**
     * 分页查询看板列表。
     *
     * @param request 查询条件
     * @return 看板列表
     */
    List<DashboardDO> selectPageByRequest(@Param("request") DashboardPageRequest request);

    /**
     * 查询最近的已更新看板（用于兜底默认看板）。
     *
     * @return 最近的看板，未查询到返回 null
     */
    DashboardDO selectLatestOrderByUpdateTime();

    /**
     * 新增看板。
     *
     * @param dataObject 看板实体
     * @return 影响行数
     */
    int insert(DashboardDO dataObject);

    /**
     * 根据 ID 更新看板。
     *
     * @param dataObject 看板实体
     * @return 影响行数
     */
    int updateById(DashboardDO dataObject);

    /**
     * 根据 ID 硬删除看板。
     *
     * @param id 看板 ID
     * @return 影响行数
     */
    int deleteById(@Param("id") Integer id);

    /**
     * 清除所有看板的默认标识。
     */
    int clearDefaultFlag();

    /**
     * 查询默认看板。
     *
     * @return 默认看板，未查询到返回 null
     */
    DashboardDO selectByDefaultFlag();
}