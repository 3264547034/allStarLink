package com.allstarlink.dashboard.module.meta.dao.mapper;

import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaSchemaPageRequest;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 元数据源 Mapper。
 *
 * @author Melody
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

    /**
     * 按名称查询元数据源。
     *
     * @param name 名称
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
            "where name = #{name}",
            "limit 1"
    })
    MetaSchemaDO selectByName(@Param("name") String name);

    @Select({
            "<script>",
            "select count(1)",
            "from meta_schema",
            "where 1 = 1",
            "<if test='request.keyword != null and request.keyword != \"\"'>",
            "  and (name like concat('%', #{request.keyword}, '%')",
            "   or name_zh like concat('%', #{request.keyword}, '%'))",
            "</if>",
            "<if test='request.engine != null and request.engine != \"\"'>",
            "  and engine = #{request.engine}",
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
            "<if test='request.engine != null and request.engine != \"\"'>",
            "  and engine = #{request.engine}",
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
     * 新增元数据源。
     *
     * @param dataObject 元数据源对象
     * @return 影响行数
     */
    @Insert({
            "insert into meta_schema(",
            " name, engine, name_zh, conf, status, sync_status, sync_message, sync_time",
            ") values (",
            " #{name}, #{engine}, #{nameZh}, #{conf}, #{status}, #{syncStatus}, #{syncMessage}, #{syncTime}",
            ")"
    })
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(MetaSchemaDO dataObject);

    /**
     * 更新元数据源。
     *
     * @param dataObject 元数据源对象
     * @return 影响行数
     */
    @Update({
            "update meta_schema",
            "set name = #{name},",
            "    engine = #{engine},",
            "    name_zh = #{nameZh},",
            "    conf = #{conf},",
            "    status = #{status}",
            "where id = #{id}"
    })
    int updateById(MetaSchemaDO dataObject);

    /**
     * 删除元数据源。
     *
     * @param id 主键 ID
     * @return 影响行数
     */
    @Delete({
            "delete from meta_schema",
            "where id = #{id}"
    })
    int deleteById(@Param("id") Long id);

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
