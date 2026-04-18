package com.allstarlink.dashboard.module.map.dao.mapper;

import com.allstarlink.dashboard.module.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.module.map.model.request.MapBoundsRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

@Mapper
public interface MapQueryMapper {

    @Select({
            "<script>",
            "select count(1) from (",
            " select 'ALLSTARLINK' as source, concat(node_type, ':', node_id) as source_node_id,",
            "        callsign as name, latitude, longitude,",
            "        case when ifnull(is_active, 0) = 1 then 'ONLINE' else 'OFFLINE' end as online_status",
            "   from dim_nodes",
            " union all",
            " select 'AREDN' as source, name as source_node_id,",
            "        name as name, coalesce(mlat, lat) as latitude, coalesce(mlon, lon) as longitude,",
            "        case when ifnull(online, 0) = 1 then 'ONLINE' else 'OFFLINE' end as online_status",
            "   from dim_aredn_nodes_detail",
            " union all",
            " select 'BRANDMEISTER' as source, concat(device_type, ':', node_id) as source_node_id,",
            "        callsign as name, lat as latitude, lon as longitude,",
            "        case when ifnull(online, 0) = 1 then 'ONLINE' else 'OFFLINE' end as online_status",
            "   from dim_bm_device",
            " ) unified_nodes",
            "<where>",
            " and longitude between #{request.minLng} and #{request.maxLng}",
            " and latitude between #{request.minLat} and #{request.maxLat}",
            "<if test=\"request.source != null and request.source != ''\">",
            " and source = #{request.source}",
            "</if>",
            "<if test=\"request.onlineStatus != null and request.onlineStatus != ''\">",
            " and online_status = #{request.onlineStatus}",
            "</if>",
            "</where>",
            "</script>"
    })
    long countMappableByBounds(@Param("request") MapBoundsRequest request);

    @Select({
            "<script>",
            "select concat(source, ':', source_node_id) as node_id, source, source_node_id, name, latitude, longitude, online_status",
            " from (",
            " select 'ALLSTARLINK' as source, concat(node_type, ':', node_id) as source_node_id,",
            "        callsign as name, latitude, longitude,",
            "        case when ifnull(is_active, 0) = 1 then 'ONLINE' else 'OFFLINE' end as online_status,",
            "        update_time",
            "   from dim_nodes",
            " union all",
            " select 'AREDN' as source, name as source_node_id,",
            "        name as name, coalesce(mlat, lat) as latitude, coalesce(mlon, lon) as longitude,",
            "        case when ifnull(online, 0) = 1 then 'ONLINE' else 'OFFLINE' end as online_status,",
            "        update_time",
            "   from dim_aredn_nodes_detail",
            " union all",
            " select 'BRANDMEISTER' as source, concat(device_type, ':', node_id) as source_node_id,",
            "        callsign as name, lat as latitude, lon as longitude,",
            "        case when ifnull(online, 0) = 1 then 'ONLINE' else 'OFFLINE' end as online_status,",
            "        update_time",
            "   from dim_bm_device",
            " ) unified_nodes",
            "<where>",
            " and longitude between #{request.minLng} and #{request.maxLng}",
            " and latitude between #{request.minLat} and #{request.maxLat}",
            "<if test=\"request.source != null and request.source != ''\">",
            " and source = #{request.source}",
            "</if>",
            "<if test=\"request.onlineStatus != null and request.onlineStatus != ''\">",
            " and online_status = #{request.onlineStatus}",
            "</if>",
            "</where>",
            " order by update_time desc, node_id desc",
            " limit #{limit}",
            "</script>"
    })
    List<MapNodeDO> selectNodesByBounds(@Param("request") MapBoundsRequest request, @Param("limit") int limit);
}
