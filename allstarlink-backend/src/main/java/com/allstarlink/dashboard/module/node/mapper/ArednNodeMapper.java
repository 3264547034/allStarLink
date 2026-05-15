package com.allstarlink.dashboard.module.node.mapper;

import com.allstarlink.dashboard.module.node.model.entity.ArednNodeDO;
import com.allstarlink.dashboard.module.node.model.req.ArednNodePageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * AREDN 节点 MyBatis Mapper。
 *
 * @author Melody
 */
@Mapper
public interface ArednNodeMapper {

    @Select({
            "<script>",
            "select count(1)",
            "from dim_aredn_node_detail",
            "<where>",
            "<if test=\"request.online != null\">",
            " and online = #{request.online}",
            "</if>",
            "<if test=\"request.rfStatus != null and request.rfStatus != ''\">",
            " and rf_status = #{request.rfStatus}",
            "</if>",
            "<if test=\"request.meshSupernode != null\">",
            " and mesh_supernode = #{request.meshSupernode}",
            "</if>",
            "<if test=\"request.country != null and request.country != ''\">",
            " and country = #{request.country}",
            "</if>",
            "<if test=\"request.city != null and request.city != ''\">",
            " and city = #{request.city}",
            "</if>",
            "<if test=\"request.hasValidLocation != null and request.hasValidLocation\">",
            " and coalesce(mlat, lat) is not null and coalesce(mlon, lon) is not null",
            "</if>",
            "<if test=\"request.hasValidLocation != null and !request.hasValidLocation\">",
            " and (coalesce(mlat, lat) is null or coalesce(mlon, lon) is null)",
            "</if>",
            "<if test=\"request.keyword != null and request.keyword != ''\">",
            " and (",
            "     lower(name) like concat('%', lower(#{request.keyword}), '%')",
            "     or lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            "     or lower(device_model) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "</script>"
    })
    long countByRequest(@Param("request") ArednNodePageRequest request);

    @Select({
            "<script>",
            "select",
            " name,",
            " callsign,",
            " online,",
            " country,",
            " city,",
            " coalesce(mlat, lat) as latitude,",
            " coalesce(mlon, lon) as longitude,",
            " from_unixtime(lastseen) as lastSeen,",
            " device_model as deviceModel,",
            " firmware_version as firmwareVersion,",
            " rf_status as rfStatus,",
            " active_tunnel_count as activeTunnelCount,",
            " update_time as updateTime",
            "from dim_aredn_node_detail",
            "<where>",
            "<if test=\"request.online != null\">",
            " and online = #{request.online}",
            "</if>",
            "<if test=\"request.rfStatus != null and request.rfStatus != ''\">",
            " and rf_status = #{request.rfStatus}",
            "</if>",
            "<if test=\"request.meshSupernode != null\">",
            " and mesh_supernode = #{request.meshSupernode}",
            "</if>",
            "<if test=\"request.country != null and request.country != ''\">",
            " and country = #{request.country}",
            "</if>",
            "<if test=\"request.city != null and request.city != ''\">",
            " and city = #{request.city}",
            "</if>",
            "<if test=\"request.hasValidLocation != null and request.hasValidLocation\">",
            " and coalesce(mlat, lat) is not null and coalesce(mlon, lon) is not null",
            "</if>",
            "<if test=\"request.hasValidLocation != null and !request.hasValidLocation\">",
            " and (coalesce(mlat, lat) is null or coalesce(mlon, lon) is null)",
            "</if>",
            "<if test=\"request.keyword != null and request.keyword != ''\">",
            " and (",
            "     lower(name) like concat('%', lower(#{request.keyword}), '%')",
            "     or lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            "     or lower(device_model) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "order by update_time desc, name asc",
            "limit #{request.pageSize} offset #{request.offset}",
            "</script>"
    })
    List<ArednNodeDO> selectPageByRequest(@Param("request") ArednNodePageRequest request);

    /**
     * 统计 AREDN 节点总数。
     *
     * @return 节点总数
     */
    @Select("select count(1) from dim_aredn_node_detail")
    long countTotal();

    /**
     * 统计 AREDN 在线节点数。
     *
     * @return 在线节点数
     */
    @Select("select count(1) from dim_aredn_node_detail where ifnull(online, 0) = 1")
    long countOnline();

    @Select({
            "select",
            " id,",
            " name,",
            " callsign,",
            " online,",
            " lat,",
            " lon,",
            " mlat,",
            " mlon,",
            " coalesce(mlat, lat) as latitude,",
            " coalesce(mlon, lon) as longitude,",
            " gridsquare,",
            " country,",
            " continent,",
            " city,",
            " from_unixtime(lastseen) as lastSeen,",
            " from_unixtime(firstseen) as firstSeen,",
            " device_model as deviceModel,",
            " board_id as boardId,",
            " hardware,",
            " firmware_mfg as firmwareMfg,",
            " firmware_version as firmwareVersion,",
            " mesh_gateway as meshGateway,",
            " mesh_supernode as meshSupernode,",
            " description,",
            " active_tunnel_count as activeTunnelCount,",
            " legacy_tunnel_count as legacyTunnelCount,",
            " wireguard_tunnel_count as wireguardTunnelCount,",
            " rf_status as rfStatus,",
            " rf_mode as rfMode,",
            " uptime,",
            " dtdlink_ip as dtdlinkIp,",
            " freememory,",
            " cast(node_details as char) as nodeDetails,",
            " cast(tunnels as char) as tunnels,",
            " cast(meshrf as char) as meshrf,",
            " cast(sysinfo as char) as sysinfo,",
            " cast(interfaces as char) as interfaces,",
            " batch_no as batchNo,",
            " create_time as createTime,",
            " update_time as updateTime",
            "from dim_aredn_node_detail",
            "where name = #{name}",
            "limit 1"
    })
    ArednNodeDO selectByName(@Param("name") String name);
}
