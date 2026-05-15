package com.allstarlink.dashboard.module.metric.dao.mapper;

import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricPageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/**
 * 指标定义 Mapper。
 *
 * @author Melody
 */
@Mapper
public interface MetricMapper {

    MetricDO selectById(@Param("id") Long id);

    List<MetricDO> selectByIds(@Param("ids") List<Long> ids);

    long countByRequest(@Param("request") MetricPageRequest request);

    List<MetricDO> selectPageByRequest(@Param("request") MetricPageRequest request);

    long countActiveBySchemaId(@Param("schemaId") Long schemaId);

    int insert(MetricDO dataObject);

    int updateById(MetricDO dataObject);

    int logicDeleteById(@Param("id") Long id);
}
