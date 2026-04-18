package com.allstarlink.dashboard.module.maptile.dao.mapper;

import com.allstarlink.dashboard.module.maptile.model.dto.MapTilePointDto;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 历史点切片查询 Mapper。
 */
@Mapper
public interface MapTilePointMapper {

    @Select({
            "select",
            "  node_id as nodeId,",
            "  batch_no as batchNo,",
            "  callsign,",
            "  frequency,",
            "  tone,",
            "  location,",
            "  country,",
            "  site_name as siteName,",
            "  affiliation,",
            "  connections,",
            "  latitude,",
            "  longitude",
            "from ods_asl_node_online_list",
            "where batch_no = #{batchNo}",
            "  and latitude is not null",
            "  and longitude is not null",
            "  and latitude between -90 and 90",
            "  and longitude between -180 and 180"
    })
    List<MapTilePointDto> selectPointsByBatchNo(@Param("batchNo") String batchNo);
}
