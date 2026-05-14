package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.service.JdbcQueryService;
import com.allstarlink.dashboard.module.metric.enums.MetricTypeEnum;
import com.allstarlink.dashboard.module.metric.model.dto.MetricSqlConfDto;
import com.allstarlink.dashboard.module.metric.model.entity.MetricDO;
import org.springframework.stereotype.Component;

/**
 * SQL 指标查询策略。
 *
 * @author Melody
 */
@Component
public class SqlMetricQueryStrategy extends AbstractMetricQueryStrategy {

    private final JdbcQueryService jdbcQueryService;

    private final MetricJsonCodec metricJsonCodec;

    public SqlMetricQueryStrategy(JdbcQueryService jdbcQueryService, MetricJsonCodec metricJsonCodec) {
        this.jdbcQueryService = jdbcQueryService;
        this.metricJsonCodec = metricJsonCodec;
    }

    @Override
    public MetricTypeEnum supportType() {
        return MetricTypeEnum.SQL_METRICS;
    }

    @Override
    protected QueryResult doExecute(MetricDO metric, MetricResolvedQuery resolvedQuery) {
        // 1. 先从 SQL 配置中提取原始查询语句，确保遵循“直接展示 SQL 结果”的约束。
        MetricSqlConfDto sqlConf = metricJsonCodec.readObject(metric.getSqlConf(), MetricSqlConfDto.class);
        String sql = sqlConf == null ? null : sqlConf.getSql();
        if (StrUtil.isBlank(sql)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "sql metric sql cannot be blank");
        }

        // 2. 再委派给统一 JDBC 查询服务执行，不叠加任何维度、过滤或时间修饰。
        return jdbcQueryService.execute(metric.getSchemaId(), sql);
    }
}
