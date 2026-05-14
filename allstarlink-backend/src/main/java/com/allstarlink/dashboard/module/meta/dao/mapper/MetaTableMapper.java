package com.allstarlink.dashboard.module.meta.dao.mapper;

import com.allstarlink.dashboard.module.meta.model.entity.MetaTableDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaTablePageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 元数据表 Mapper。
 *
 * @author Melody
 */
@Mapper
public interface MetaTableMapper {

    List<MetaTableDO> selectBySchemaId(@Param("schemaId") Long schemaId);

    List<MetaTableDO> selectByIds(@Param("ids") List<Long> ids);

    MetaTableDO selectById(@Param("id") Long id);

    long countByRequest(@Param("request") MetaTablePageRequest request);

    List<MetaTableDO> selectPageByRequest(@Param("request") MetaTablePageRequest request);

    int insert(MetaTableDO dataObject);

    int updateSyncInfo(MetaTableDO dataObject);

    int updateEditableFields(@Param("id") Long id,
                             @Param("nameZh") String nameZh,
                             @Param("description") String description,
                             @Param("status") Integer status);

    int markDeleted(@Param("id") Long id, @Param("syncTime") LocalDateTime syncTime);

    int logicDeleteById(@Param("id") Long id, @Param("syncTime") LocalDateTime syncTime);
}
