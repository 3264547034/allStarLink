package com.allstarlink.dashboard.domain.node.dao.mapper;

import com.allstarlink.dashboard.domain.node.dao.entity.NodeDO;
import com.allstarlink.dashboard.domain.node.model.request.NodePageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

@Mapper
public interface NodeMapper {

    @Select({
            "<script>",
            "select count(1) from node_record",
            "<where>",
            "<if test='request.source != null and request.source != \"\"'>",
            " and source = #{request.source}",
            "</if>",
            "<if test='request.onlineStatus != null and request.onlineStatus != \"\"'>",
            " and online_status = #{request.onlineStatus}",
            "</if>",
            "<if test='request.country != null and request.country != \"\"'>",
            " and country = #{request.country}",
            "</if>",
            "<if test='request.city != null and request.city != \"\"'>",
            " and city = #{request.city}",
            "</if>",
            "<if test='request.hasValidLocation != null'>",
            " and has_valid_location = #{request.hasValidLocation}",
            "</if>",
            "<if test='request.keyword != null and request.keyword != \"\"'>",
            " and (",
            " lower(name) like concat('%', lower(#{request.keyword}), '%')",
            " or lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            " or lower(source_node_id) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "</script>"
    })
    long countByRequest(@Param("request") NodePageRequest request);

    @Select({
            "<script>",
            "select node_id, source, source_node_id, name, callsign, country, city, latitude, longitude,",
            " has_valid_location, online_status, last_seen, update_time, source_payload_ref, source_attributes_json",
            " from node_record",
            "<where>",
            "<if test='request.source != null and request.source != \"\"'>",
            " and source = #{request.source}",
            "</if>",
            "<if test='request.onlineStatus != null and request.onlineStatus != \"\"'>",
            " and online_status = #{request.onlineStatus}",
            "</if>",
            "<if test='request.country != null and request.country != \"\"'>",
            " and country = #{request.country}",
            "</if>",
            "<if test='request.city != null and request.city != \"\"'>",
            " and city = #{request.city}",
            "</if>",
            "<if test='request.hasValidLocation != null'>",
            " and has_valid_location = #{request.hasValidLocation}",
            "</if>",
            "<if test='request.keyword != null and request.keyword != \"\"'>",
            " and (",
            " lower(name) like concat('%', lower(#{request.keyword}), '%')",
            " or lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            " or lower(source_node_id) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            " order by update_time desc, node_id desc",
            " limit #{request.pageSize} offset #{request.offset}",
            "</script>"
    })
    List<NodeDO> selectPageByRequest(@Param("request") NodePageRequest request);

    @Select("select node_id, source, source_node_id, name, callsign, country, city, latitude, longitude, has_valid_location, online_status, last_seen, update_time, source_payload_ref, source_attributes_json from node_record where node_id = #{nodeId}")
    NodeDO selectByNodeId(@Param("nodeId") Long nodeId);
}
