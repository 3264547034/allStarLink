package com.allstarlink.dashboard.module.node.mapper;

import com.allstarlink.dashboard.module.node.model.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.module.node.model.req.AllStarLinkNodePageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * AllStarLink 节点 MyBatis Mapper。
 *
 * @author Melody
 */
@Mapper
public interface AllStarLinkNodeMapper {

    /**
     * 统计符合条件的节点数量。
     *
     * @param request 查询条件
     * @return 节点数量
     */
    @Select({
            "<script>",
            "select count(1)",
            "from dim_asl_node_detail",
            "<where>",
            "<if test=\"request.nodeType != null and request.nodeType != ''\">",
            " and node_type = #{request.nodeType}",
            "</if>",
            "<if test=\"request.active != null\">",
            " and is_active = #{request.active}",
            "</if>",
            "<if test=\"request.bridge != null\">",
            " and is_bridge = #{request.bridge}",
            "</if>",
            "<if test=\"request.country != null and request.country != ''\">",
            " and country = #{request.country}",
            "</if>",
            "<if test=\"request.city != null and request.city != ''\">",
            " and city = #{request.city}",
            "</if>",
            "<if test=\"request.hasValidLocation != null and request.hasValidLocation\">",
            " and latitude is not null and longitude is not null",
            "</if>",
            "<if test=\"request.hasValidLocation != null and !request.hasValidLocation\">",
            " and (latitude is null or longitude is null)",
            "</if>",
            "<if test=\"request.keyword != null and request.keyword != ''\">",
            " and (",
            "     lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            "     or cast(node_id as char) like concat('%', #{request.keyword}, '%')",
            "     or lower(site_name) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "</script>"
    })
    long countByRequest(@Param("request") AllStarLinkNodePageRequest request);

    /**
     * 分页查询节点列表。
     *
     * @param request 查询条件
     * @return 节点列表
     */
    @Select({
            "<script>",
            "select",
            " node_id as nodeId,",
            " node_type as nodeType,",
            " callsign,",
            " frequency,",
            " tone,",
            " site_name as siteName,",
            " country,",
            " city,",
            " is_active as isActive,",
            " last_seen as lastSeen,",
            " current_link_count as currentLinkCount,",
            " update_time as updateTime",
            "from dim_asl_node_detail",
            "<where>",
            "<if test=\"request.nodeType != null and request.nodeType != ''\">",
            " and node_type = #{request.nodeType}",
            "</if>",
            "<if test=\"request.active != null\">",
            " and is_active = #{request.active}",
            "</if>",
            "<if test=\"request.bridge != null\">",
            " and is_bridge = #{request.bridge}",
            "</if>",
            "<if test=\"request.country != null and request.country != ''\">",
            " and country = #{request.country}",
            "</if>",
            "<if test=\"request.city != null and request.city != ''\">",
            " and city = #{request.city}",
            "</if>",
            "<if test=\"request.hasValidLocation != null and request.hasValidLocation\">",
            " and latitude is not null and longitude is not null",
            "</if>",
            "<if test=\"request.hasValidLocation != null and !request.hasValidLocation\">",
            " and (latitude is null or longitude is null)",
            "</if>",
            "<if test=\"request.keyword != null and request.keyword != ''\">",
            " and (",
            "     lower(callsign) like concat('%', lower(#{request.keyword}), '%')",
            "     or cast(node_id as char) like concat('%', #{request.keyword}, '%')",
            "     or lower(site_name) like concat('%', lower(#{request.keyword}), '%')",
            " )",
            "</if>",
            "</where>",
            "order by update_time desc, node_id desc",
            "limit #{request.pageSize} offset #{request.offset}",
            "</script>"
    })
    List<AllStarLinkNodeDO> selectPageByRequest(@Param("request") AllStarLinkNodePageRequest request);

    /**
     * 统计 AllStarLink 节点总数。
     *
     * @return 节点总数
     */
    @Select("select count(1) from dim_asl_node_detail")
    long countTotal();

    /**
     * 统计 AllStarLink 在线节点数。
     *
     * @return 在线节点数
     */
    @Select("select count(1) from dim_asl_node_detail where ifnull(is_active, 0) = 1")
    long countOnline();

    /**
     * 按主键查询节点详情。
     *
     * @param nodeType 节点类型
     * @param nodeId 节点 ID
     * @return 节点详情
     */
    @Select({
            "select",
            " node_id as nodeId,",
            " node_type as nodeType,",
            " callsign,",
            " frequency,",
            " tone,",
            " owner,",
            " affiliation,",
            " site_name as siteName,",
            " features,",
            " affiliation_type as affiliationType,",
            " country,",
            " continent,",
            " is_active as isActive,",
            " last_seen as lastSeen,",
            " node_rank as nodeRank,",
            " mobility_type as mobilityType,",
            " first_seen_at as firstSeenAt,",
            " create_time as createTime,",
            " update_time as updateTime,",
            " latitude,",
            " longitude,",
            " location_desc as locationDesc,",
            " is_mobile as isMobile,",
            " app_version as appVersion,",
            " is_bridge as isBridge,",
            " access_webtransceiver as accessWebtransceiver,",
            " ip_address as ipAddress,",
            " timezone_offset as timezoneOffset,",
            " is_nnx as isNnx,",
            " hardware_type as hardwareType,",
            " total_keyups as totalKeyups,",
            " history_total_keyups as historyTotalKeyups,",
            " total_tx_time as totalTxTime,",
            " history_tx_time as historyTxTime,",
            " avg_talk_length as avgTalkLength,",
            " access_telephoneportal as accessTelephoneportal,",
            " access_functionlist as accessFunctionlist,",
            " access_reverseautopatch as accessReverseautopatch,",
            " seqno,",
            " timeout,",
            " apprptuptime,",
            " totalexecdcommands,",
            " max_uptime as maxUptime,",
            " current_link_count as currentLinkCount,",
            " city",
            "from dim_asl_node_detail",
            "where node_type = #{nodeType} and node_id = #{nodeId}",
            "limit 1"
    })
    AllStarLinkNodeDO selectByNodeTypeAndNodeId(@Param("nodeType") String nodeType, @Param("nodeId") Integer nodeId);
}
