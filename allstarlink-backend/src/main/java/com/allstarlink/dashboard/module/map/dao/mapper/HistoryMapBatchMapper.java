package com.allstarlink.dashboard.module.map.dao.mapper;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 历史地图批次查询 Mapper。
 */
@Mapper
public interface HistoryMapBatchMapper {

    /**
     * 查询某一天存在点数据的批次号列表。
     *
     * @param dateKey 日期前缀，格式 yyyyMMdd
     * @return 批次号列表
     */
    @Select({
            "select distinct batch_no",
            "from ods_asl_node_online_list",
            "where batch_no like concat(#{dateKey}, '%')",
            "order by batch_no asc"
    })
    List<String> selectBatchNosByDateKey(@Param("dateKey") String dateKey);
}
