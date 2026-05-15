package com.allstarlink.dashboard.module.meta.support;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * 元数据采集器工厂。
 *
 * @author Melody
 */
@Component
public class MetaCollectorFactory {

    private final Map<EngineType, MetaCollector> collectorMap = new EnumMap<EngineType, MetaCollector>(EngineType.class);

    public MetaCollectorFactory(List<MetaCollector> collectors) {
        for (MetaCollector collector : collectors) {
            collectorMap.put(collector.supportType(), collector);
        }
    }

    /**
     * 按数据源引擎获取对应采集器。
     *
     * @param engineType 数据源引擎
     * @return 元数据采集器
     */
    public MetaCollector getCollector(EngineType engineType) {
        MetaCollector collector = collectorMap.get(engineType);
        if (collector == null) {
            throw new BusinessException(BaseErrorCode.CLIENT_ERROR, "Unsupported meta schema engine: " + engineType);
        }
        return collector;
    }
}
