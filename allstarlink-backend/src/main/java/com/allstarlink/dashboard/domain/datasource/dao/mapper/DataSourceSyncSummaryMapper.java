package com.allstarlink.dashboard.domain.datasource.dao.mapper;

import com.allstarlink.dashboard.domain.datasource.dao.entity.DataSourceSyncSummaryDO;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

import java.util.List;

@Mapper
public interface DataSourceSyncSummaryMapper {

    @Select("select source, sync_status, last_sync_time, total_nodes, online_nodes, message from datasource_sync_summary order by source")
    List<DataSourceSyncSummaryDO> selectAll();
}
