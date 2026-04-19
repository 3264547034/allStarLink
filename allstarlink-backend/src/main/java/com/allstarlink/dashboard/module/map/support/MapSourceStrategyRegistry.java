package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 地图数据源策略注册表。
 */
@Component
public class MapSourceStrategyRegistry {

    private final Map<MapSourceEnum, MapSourceStrategy> strategyMap;

    public MapSourceStrategyRegistry(List<MapSourceStrategy> strategies) {
        this.strategyMap = new LinkedHashMap<MapSourceEnum, MapSourceStrategy>();
        for (MapSourceStrategy item : strategies) {
            strategyMap.put(item.getSource(), item);
        }
    }

    /**
     * 根据数据源路由标识获取策略。
     *
     * @param sourceCode 路由标识
     * @return 数据源策略
     */
    public MapSourceStrategy getRequiredStrategy(String sourceCode) {
        return getRequiredStrategy(MapSourceEnum.fromCode(sourceCode));
    }

    /**
     * 根据数据源枚举获取策略。
     *
     * @param source 数据源枚举
     * @return 数据源策略
     */
    public MapSourceStrategy getRequiredStrategy(MapSourceEnum source) {
        MapSourceStrategy strategy = strategyMap.get(source);
        if (strategy == null) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "未找到对应的数据源策略: " + source.getCode());
        }
        return strategy;
    }
}
