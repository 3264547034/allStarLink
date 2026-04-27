package com.allstarlink.dashboard.module.meta.dao.mapper;

import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 元数据字段 Mapper。
 *
 * @author Codex
 */
@Mapper
public interface MetaFieldMapper {

    /**
     * 按元数据表查询字段列表。
     *
     * @param tableId 元数据表 ID
     * @return 元数据字段列表
     */
    @Select({
            "select",
            " id,",
            " table_id as tableId,",
            " table_name as tableName,",
            " name,",
            " name_zh as nameZh,",
            " data_type as dataType,",
            " column_comment as columnComment,",
            " description,",
            " ordinal_position as ordinalPosition,",
            " is_nullable as isNullable,",
            " column_key as columnKey,",
            " sync_time as syncTime,",
            " is_deleted as isDeleted,",
            " create_time as createTime,",
            " update_time as updateTime",
            "from meta_field",
            "where table_id = #{tableId}"
    })
    List<MetaFieldDO> selectByTableId(@Param("tableId") Long tableId);

    /**
     * 新增元数据字段。
     *
     * @param dataObject 元数据字段
     * @return 影响行数
     */
    @Insert({
            "insert into meta_field(",
            " table_id, table_name, name, name_zh, data_type, column_comment, description,",
            " ordinal_position, is_nullable, column_key, sync_time, is_deleted",
            ") values (",
            " #{tableId}, #{tableName}, #{name}, #{nameZh}, #{dataType}, #{columnComment}, #{description},",
            " #{ordinalPosition}, #{isNullable}, #{columnKey}, #{syncTime}, #{isDeleted}",
            ")"
    })
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(MetaFieldDO dataObject);

    /**
     * 更新元数据字段同步结果。
     *
     * @param dataObject 元数据字段
     * @return 影响行数
     */
    @Update({
            "update meta_field",
            "set table_name = #{tableName},",
            "    data_type = #{dataType},",
            "    column_comment = #{columnComment},",
            "    ordinal_position = #{ordinalPosition},",
            "    is_nullable = #{isNullable},",
            "    column_key = #{columnKey},",
            "    sync_time = #{syncTime},",
            "    is_deleted = #{isDeleted}",
            "where id = #{id}"
    })
    int updateSyncInfo(MetaFieldDO dataObject);

    /**
     * 标记字段已删除。
     *
     * @param id 主键 ID
     * @param syncTime 同步时间
     * @return 影响行数
     */
    @Update({
            "update meta_field",
            "set is_deleted = 1,",
            "    sync_time = #{syncTime}",
            "where id = #{id}",
            "  and is_deleted = 0"
    })
    int markDeleted(@Param("id") Long id, @Param("syncTime") LocalDateTime syncTime);

    /**
     * 按表标记全部字段已删除。
     *
     * @param tableId 元数据表 ID
     * @param syncTime 同步时间
     * @return 影响行数
     */
    @Update({
            "update meta_field",
            "set is_deleted = 1,",
            "    sync_time = #{syncTime}",
            "where table_id = #{tableId}",
            "  and is_deleted = 0"
    })
    int markDeletedByTableId(@Param("tableId") Long tableId, @Param("syncTime") LocalDateTime syncTime);
}
