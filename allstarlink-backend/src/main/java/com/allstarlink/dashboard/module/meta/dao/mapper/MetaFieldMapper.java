package com.allstarlink.dashboard.module.meta.dao.mapper;

import com.allstarlink.dashboard.module.meta.model.entity.MetaFieldDO;
import com.allstarlink.dashboard.module.meta.model.request.MetaFieldPageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 元数据字段 Mapper。
 *
 * @author Melody
 */
@Mapper
public interface MetaFieldMapper {

    List<MetaFieldDO> selectByTableId(@Param("tableId") Long tableId);

    List<MetaFieldDO> selectByIds(@Param("ids") List<Long> ids);

    MetaFieldDO selectById(@Param("id") Long id);

    long countByRequest(@Param("request") MetaFieldPageRequest request);

    List<MetaFieldDO> selectPageByRequest(@Param("request") MetaFieldPageRequest request);

    int insert(MetaFieldDO dataObject);

    int updateSyncInfo(MetaFieldDO dataObject);

    int updateEditableFields(@Param("id") Long id,
                             @Param("nameZh") String nameZh,
                             @Param("description") String description,
                             @Param("status") Integer status);

    int markDeleted(@Param("id") Long id, @Param("syncTime") LocalDateTime syncTime);

    int logicDeleteById(@Param("id") Long id, @Param("syncTime") LocalDateTime syncTime);

    int markDeletedByTableId(@Param("tableId") Long tableId, @Param("syncTime") LocalDateTime syncTime);
}
