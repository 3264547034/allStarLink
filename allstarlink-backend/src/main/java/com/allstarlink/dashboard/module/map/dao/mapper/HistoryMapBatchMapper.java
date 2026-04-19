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
    List<String> selectAllStarLinkBatchNosByDateKey(@Param("dateKey") String dateKey);

    /**
     * 查询某一天存在 AREDN 点数据的批次号列表。
     *
     * @param dateKey 日期前缀，格式 yyyyMMdd
     * @return 批次号列表
     */
    @Select({
            "select distinct cast(batch_no as char)",
            "from ods_aredn_node_online_details",
            "where cast(batch_no as char) like concat(#{dateKey}, '%')",
            "order by batch_no asc"
    })
    List<String> selectArednBatchNosByDateKey(@Param("dateKey") String dateKey);

    /**
     * 查询某一天存在 BrandMeister TG 拓扑数据的批次号列表。
     *
     * @param dateKey 日期前缀，格式 yyyyMMdd
     * @return 批次号列表
     */
    @Select({
            "select distinct cast(batch_no as char)",
            "from ods_bm_talkgroup_all_1h",
            "where cast(batch_no as char) like concat(#{dateKey}, '%')",
            "order by cast(batch_no as char) asc"
    })
    List<String> selectBrandMeisterBatchNosByDateKey(@Param("dateKey") String dateKey);
}
