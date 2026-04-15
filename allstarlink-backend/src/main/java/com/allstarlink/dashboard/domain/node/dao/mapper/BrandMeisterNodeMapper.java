package com.allstarlink.dashboard.domain.node.dao.mapper;

import com.allstarlink.dashboard.domain.node.dao.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.domain.node.model.request.BrandMeisterNodePageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * BrandMeister 节点 MyBatis Mapper。
 *
 * @author Codex
 */
@Mapper
public interface BrandMeisterNodeMapper {

    @Select({
            "<script>",
            "select count(1)",
            "from dim_bm_device",
            "<where>",
            "<if test=\"request.deviceType != null\">",
            " and device_type = #{request.deviceType}",
            "</if>",
            "<if test=\"request.online != null\">",
            " and online = #{request.online}",
            "</if>",
            "<if test=\"request.masterId != null\">",
            " and master_id = #{request.masterId}",
            "</if>",
            "<if test=\"request.country != null and request.country != ''\">",
            " and country = #{request.country}",
            "</if>",
            "<if test=\"request.city != null and request.city != ''\">",
            " and city = #{request.city}",
            "</if>",
            "<if test=\"request.hasValidLocation != null and request.hasValidLocation\">",
            " and lat is not null and lon is not null",
            "</if>",
            "<if test=\"request.hasValidLocation != null and !request.hasValidLocation\">",
            " and (lat is null or lon is null)",
            "</if>",
            "<if test=\"request.keyword != null and request.keyword != ''\">",
            " and (",
            "     lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            "     or cast(node_id as char) like concat('%', #{request.keyword}, '%')",
            "     or lower(city) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "</script>"
    })
    long countByRequest(@Param("request") BrandMeisterNodePageRequest request);

    @Select({
            "<script>",
            "select",
            " node_id as nodeId,",
            " callsign,",
            " device_type as deviceType,",
            " country,",
            " continent,",
            " city,",
            " online,",
            " master_id as masterId,",
            " update_time as updateTime",
            "from dim_bm_device",
            "<where>",
            "<if test=\"request.deviceType != null\">",
            " and device_type = #{request.deviceType}",
            "</if>",
            "<if test=\"request.online != null\">",
            " and online = #{request.online}",
            "</if>",
            "<if test=\"request.masterId != null\">",
            " and master_id = #{request.masterId}",
            "</if>",
            "<if test=\"request.country != null and request.country != ''\">",
            " and country = #{request.country}",
            "</if>",
            "<if test=\"request.city != null and request.city != ''\">",
            " and city = #{request.city}",
            "</if>",
            "<if test=\"request.hasValidLocation != null and request.hasValidLocation\">",
            " and lat is not null and lon is not null",
            "</if>",
            "<if test=\"request.hasValidLocation != null and !request.hasValidLocation\">",
            " and (lat is null or lon is null)",
            "</if>",
            "<if test=\"request.keyword != null and request.keyword != ''\">",
            " and (",
            "     lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            "     or cast(node_id as char) like concat('%', #{request.keyword}, '%')",
            "     or lower(city) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "order by update_time desc, node_id desc",
            "limit #{request.pageSize} offset #{request.offset}",
            "</script>"
    })
    List<BrandMeisterNodeDO> selectPageByRequest(@Param("request") BrandMeisterNodePageRequest request);

    @Select({
            "select",
            " id,",
            " batch_no as batchNo,",
            " node_id as nodeId,",
            " callsign,",
            " device_type as deviceType,",
            " hardware,",
            " firmware,",
            " terminal_type as terminalType,",
            " country,",
            " continent,",
            " city,",
            " online,",
            " agent,",
            " tx,",
            " rx,",
            " colorcode,",
            " status_code as statusCode,",
            " status_text as statusText,",
            " master_id as masterId,",
            " lat,",
            " lon,",
            " website,",
            " pep,",
            " agl,",
            " priorityDescription,",
            " description,",
            " cast(extra as char) as extra,",
            " create_time as createTime,",
            " update_time as updateTime",
            "from dim_bm_device",
            "where device_type = #{deviceType} and node_id = #{nodeId}",
            "limit 1"
    })
    BrandMeisterNodeDO selectByDeviceTypeAndNodeId(@Param("deviceType") Integer deviceType,
                                                   @Param("nodeId") Long nodeId);
}
