package com.allstarlink.dashboard.domain.map.dao.mapper;

import com.allstarlink.dashboard.domain.map.dao.entity.MapNodeDO;
import com.allstarlink.dashboard.domain.map.model.request.MapBoundsRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

@Mapper
public interface MapQueryMapper {

    @Select({
            "<script>",
            "select count(1) from node_record",
            "<where>",
            " has_valid_location = true",
            " and longitude between #{request.minLng} and #{request.maxLng}",
            " and latitude between #{request.minLat} and #{request.maxLat}",
            "<if test='request.source != null and request.source != \"\"'>",
            " and source = #{request.source}",
            "</if>",
            "<if test='request.onlineStatus != null and request.onlineStatus != \"\"'>",
            " and online_status = #{request.onlineStatus}",
            "</if>",
            "</where>",
            "</script>"
    })
    long countMappableByBounds(@Param("request") MapBoundsRequest request);

    @Select({
            "<script>",
            "select node_id, source, source_node_id, name, latitude, longitude, online_status",
            " from node_record",
            "<where>",
            " has_valid_location = true",
            " and longitude between #{request.minLng} and #{request.maxLng}",
            " and latitude between #{request.minLat} and #{request.maxLat}",
            "<if test='request.source != null and request.source != \"\"'>",
            " and source = #{request.source}",
            "</if>",
            "<if test='request.onlineStatus != null and request.onlineStatus != \"\"'>",
            " and online_status = #{request.onlineStatus}",
            "</if>",
            "</where>",
            " order by update_time desc, node_id desc",
            " limit #{limit}",
            "</script>"
    })
    List<MapNodeDO> selectNodesByBounds(@Param("request") MapBoundsRequest request, @Param("limit") int limit);
}
