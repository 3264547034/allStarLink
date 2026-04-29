package com.allstarlink.dashboard.module.meta.dao.mapper;

import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 元数据源 Mapper。
 *
 * @author Codex
 */
@Mapper
public interface MetaSchemaMapper {

    /**
     * 按主键查询元数据源。
     *
     * @param id 主键 ID
     * @return 元数据源
     */
    @Select({
            "select",
            " id,",
            " name,",
            " engine,",
            " name_zh as nameZh,",
            " conf,",
            " status,",
            " sync_time as syncTime,",
            " sync_status as syncStatus,",
            " sync_message as syncMessage,",
            " create_time as createTime,",
            " update_time as updateTime",
            "from meta_schema",
            "where id = #{id}",
            "limit 1"
    })
    MetaSchemaDO selectById(@Param("id") Long id);

    @Select({
            "<script>",
            "select count(1)",
            "from meta_schema",
            "where 1 = 1",
            "<if test='request.keyword != null and request.keyword != \"\"'>",
            "  and (name like concat('%', #{request.keyword}, '%')",
            "   or name_zh like concat('%', #{request.keyword}, '%'))",
            "</if>",
            "<if test='request.status != null'>",
            "  and status = #{request.status}",
            "</if>",
            "</script>"
    })
    long countByRequest(@Param("request") MetaSchemaPageRequest request);

    @Select({
            "<script>",
            "select",
            " id,",
            " name,",
            " engine,",
            " name_zh as nameZh,",
            " conf,",
            " status,",
            " sync_time as syncTime,",
            " sync_status as syncStatus,",
            " sync_message as syncMessage,",
            " create_time as createTime,",
            " update_time as updateTime",
            "from meta_schema",
            "where 1 = 1",
            "<if test='request.keyword != null and request.keyword != \"\"'>",
            "  and (name like concat('%', #{request.keyword}, '%')",
            "   or name_zh like concat('%', #{request.keyword}, '%'))",
            "</if>",
            "<if test='request.status != null'>",
            "  and status = #{request.status}",
            "</if>",
            "order by update_time desc, id desc",
            "limit #{request.pageSize} offset #{request.offset}",
            "</script>"
    })
    List<MetaSchemaDO> selectPageByRequest(@Param("request") MetaSchemaPageRequest request);

    /**
     * 更新同步中的状态。
     *
     * @param id 主键 ID
     * @param syncStatus 同步状态
     * @param syncMessage 同步说明
     * @return 影响行数
     */
    @Update({
            "update meta_schema",
            "set sync_status = #{syncStatus},",
            "    sync_message = #{syncMessage}",
            "where id = #{id}"
    })
    int updateSyncStatus(@Param("id") Long id,
                         @Param("syncStatus") String syncStatus,
                         @Param("syncMessage") String syncMessage);

    /**
     * 更新同步结果。
     *
     * @param id 主键 ID
     * @param syncStatus 同步状态
     * @param syncMessage 同步说明
     * @param syncTime 同步时间
     * @return 影响行数
     */
    @Update({
            "update meta_schema",
            "set sync_status = #{syncStatus},",
            "    sync_message = #{syncMessage},",
            "    sync_time = #{syncTime}",
            "where id = #{id}"
    })
    int updateSyncResult(@Param("id") Long id,
                         @Param("syncStatus") String syncStatus,
                         @Param("syncMessage") String syncMessage,
                         @Param("syncTime") LocalDateTime syncTime);
}
