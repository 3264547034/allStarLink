package com.allstarlink.dashboard.module.metric.dao.mapper;

import com.allstarlink.dashboard.module.metric.model.entity.MetricCardDO;
import com.allstarlink.dashboard.module.metric.model.request.MetricCardPageRequest;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/**
 * 指标卡 Mapper。
 *
 * @author Melody
 */
@Mapper
public interface MetricCardMapper {

    MetricCardDO selectById(@Param("id") Long id);

    long countByRequest(@Param("request") MetricCardPageRequest request);

    List<MetricCardDO> selectPageByRequest(@Param("request") MetricCardPageRequest request);

    long countActiveByMetricId(@Param("metricId") Long metricId);

    int insert(MetricCardDO dataObject);

    int updateById(MetricCardDO dataObject);

    int logicDeleteById(@Param("id") Long id);
}
