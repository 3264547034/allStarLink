package com.allstarlink.dashboard.module.stats.dao.mapper;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

@Mapper
public interface StatsMapper {

    @Select({
            "select (",
            "    (select count(1) from dim_asl_node_detail)",
            "  + (select count(1) from dim_aredn_node_detail)",
            "  + (select count(1) from dim_bm_device)",
            ")"
    })
    long countAllNodes();

    @Select({
            "select (",
            "    (select count(1) from dim_asl_node_detail where ifnull(is_active, 0) = 1)",
            "  + (select count(1) from dim_aredn_node_detail where ifnull(online, 0) = 1)",
            "  + (select count(1) from dim_bm_device where ifnull(online, 0) = 1)",
            ")"
    })
    long countOnlineNodes();

    @Select({
            "select (",
            "    (select count(1) from dim_asl_node_detail where latitude is not null and longitude is not null)",
            "  + (select count(1) from dim_aredn_node_detail where coalesce(mlat, lat) is not null and coalesce(mlon, lon) is not null)",
            "  + (select count(1) from dim_bm_device where lat is not null and lon is not null)",
            ")"
    })
    long countMappableNodes();

    @Select("select 3")
    long countDataSources();
}
