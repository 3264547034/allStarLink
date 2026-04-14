package com.allstarlink.dashboard.domain.datasource.dao.mapper;

import com.allstarlink.dashboard.domain.datasource.dao.entity.DataSourceSyncSummaryDO;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

import java.util.List;

@Mapper
public interface DataSourceSyncSummaryMapper {

    @Select({
            "select * from (",
            " select 'ALLSTARLINK' as source,",
            "        'READY' as sync_status,",
            "        max(update_time) as last_sync_time,",
            "        count(1) as total_nodes,",
            "        sum(case when ifnull(is_active, 0) = 1 then 1 else 0 end) as online_nodes,",
            "        'derived from dim_nodes' as message",
            "   from dim_nodes",
            " union all",
            " select 'AREDN' as source,",
            "        'READY' as sync_status,",
            "        max(update_time) as last_sync_time,",
            "        count(1) as total_nodes,",
            "        sum(case when ifnull(online, 0) = 1 then 1 else 0 end) as online_nodes,",
            "        'derived from dim_aredn_nodes_detail' as message",
            "   from dim_aredn_nodes_detail",
            " union all",
            " select 'BRANDMEISTER' as source,",
            "        'READY' as sync_status,",
            "        max(update_time) as last_sync_time,",
            "        count(1) as total_nodes,",
            "        sum(case when ifnull(online, 0) = 1 then 1 else 0 end) as online_nodes,",
            "        'derived from dim_bm_device' as message",
            "   from dim_bm_device",
            " ) datasource_summary",
            " order by source"
    })
    List<DataSourceSyncSummaryDO> selectAll();
}
