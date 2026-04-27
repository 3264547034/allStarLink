package com.allstarlink.dashboard.module.meta.dao.mapper;

import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 元数据表 Mapper。
 *
 * @author Codex
 */
@Mapper
public interface MetaTableMapper {

    /**
     * 按元数据源查询表列表。
     *
     * @param schemaId 元数据源 ID
     * @return 元数据表列表
     */
    @Select({
            "select",
            " id,",
            " schema_id as schemaId,",
            " name,",
            " table_comment as tableComment,",
            " storage_size as storageSize,",
            " description,",
            " sync_time as syncTime,",
            " is_deleted as isDeleted,",
            " create_time as createTime,",
            " update_time as updateTime",
            "from meta_table",
            "where schema_id = #{schemaId}"
    })
    List<MetaTableDO> selectBySchemaId(@Param("schemaId") Long schemaId);

    /**
     * 新增元数据表。
     *
     * @param dataObject 元数据表
     * @return 影响行数
     */
    @Insert({
            "insert into meta_table(",
            " schema_id, name, table_comment, storage_size, description, sync_time, is_deleted",
            ") values (",
            " #{schemaId}, #{name}, #{tableComment}, #{storageSize}, #{description}, #{syncTime}, #{isDeleted}",
            ")"
    })
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(MetaTableDO dataObject);

    /**
     * 更新元数据表同步结果。
     *
     * @param dataObject 元数据表
     * @return 影响行数
     */
    @Update({
            "update meta_table",
            "set table_comment = #{tableComment},",
            "    storage_size = #{storageSize},",
            "    sync_time = #{syncTime},",
            "    is_deleted = #{isDeleted}",
            "where id = #{id}"
    })
    int updateSyncInfo(MetaTableDO dataObject);

    /**
     * 标记表已删除。
     *
     * @param id 主键 ID
     * @param syncTime 同步时间
     * @return 影响行数
     */
    @Update({
            "update meta_table",
            "set is_deleted = 1,",
            "    sync_time = #{syncTime}",
            "where id = #{id}",
            "  and is_deleted = 0"
    })
    int markDeleted(@Param("id") Long id, @Param("syncTime") LocalDateTime syncTime);
}
