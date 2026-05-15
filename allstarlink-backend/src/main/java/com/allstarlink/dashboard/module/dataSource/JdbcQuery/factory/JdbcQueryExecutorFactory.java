package com.allstarlink.dashboard.module.dataSource.JdbcQuery.factory;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.JdbcQueryErrorCode;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.executor.JdbcQueryExecutor;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * JDBC 查询执行器工厂。
 *
 * @author Melody
 */
@Component
public class JdbcQueryExecutorFactory {

    private final Map<EngineType, JdbcQueryExecutor> executorMap = new EnumMap<EngineType, JdbcQueryExecutor>(EngineType.class);

    public JdbcQueryExecutorFactory(List<JdbcQueryExecutor> executors) {
        for (JdbcQueryExecutor executor : executors) {
            executorMap.put(executor.supportType(), executor);
        }
    }

    public JdbcQueryExecutor getExecutor(EngineType engineType) {
        JdbcQueryExecutor executor = executorMap.get(engineType);
        if (executor == null) {
            throw new BusinessException(JdbcQueryErrorCode.UNSUPPORTED_ENGINE, "暂不支持的数据源类型: " + engineType);
        }
        return executor;
    }
}
