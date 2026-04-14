package com.allstarlink.dashboard.domain.stats.dao.mapper;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

@Mapper
public interface StatsMapper {

    @Select("select count(1) from node_record")
    long countAllNodes();

    @Select("select count(1) from node_record where online_status = 'ONLINE'")
    long countOnlineNodes();

    @Select("select count(1) from node_record where has_valid_location = true")
    long countMappableNodes();

    @Select("select count(1) from datasource_sync_summary")
    long countDataSources();
}
