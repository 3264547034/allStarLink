package com.allstarlink.dashboard.module.map.dao.repository.impl;

import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphEdgeDO;
import org.neo4j.driver.Record;
import org.neo4j.driver.Value;
import org.neo4j.driver.Values;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * 历史地图图查询策略抽象基类。
 */
public abstract class AbstractHistoryMapGraphQueryStrategy implements HistoryMapGraphQueryStrategy {

    /**
     * 构造单个参数值。
     *
     * @param key   参数名
     * @param value 参数值
     * @return Neo4j 参数对象
     */
    protected Value parameter(String key, Object value) {
        return Values.parameters(key, value);
    }

    /**
     * 构造参数值数组。
     *
     * @param parameters 参数键值对
     * @return Neo4j 参数对象
     */
    protected Value parameters(Object... parameters) {
        return Values.parameters(parameters);
    }

    /**
     * 将 Neo4j 查询结果转换为统一的边对象。
     *
     * @param records Neo4j 记录列表
     * @return 边对象列表
     */
    protected List<HistoryMapGraphEdgeDO> convertEdgeRecords(List<Record> records) {
        List<HistoryMapGraphEdgeDO> results = new ArrayList<HistoryMapGraphEdgeDO>(records.size());
        for (Record record : records) {
            HistoryMapGraphEdgeDO item = new HistoryMapGraphEdgeDO();
            item.setSourceNodeId(asString(record, "sourceNodeId"));
            item.setTargetNodeId(asString(record, "targetNodeId"));
            item.setSourceLng(asDouble(record, "sourceLng"));
            item.setSourceLat(asDouble(record, "sourceLat"));
            item.setTargetLng(asDouble(record, "targetLng"));
            item.setTargetLat(asDouble(record, "targetLat"));
            item.setStatus(asString(record, "status"));
            item.setDirection(asString(record, "direction"));
            item.setActive(asBoolean(record, "active"));
            results.add(item);
        }
        return results;
    }

    /**
     * 从 Neo4j 记录中读取字符串。
     *
     * @param record 记录
     * @param key    字段名
     * @return 字符串值
     */
    protected String asString(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asString();
    }

    /**
     * 从 Neo4j 记录中读取浮点数。
     *
     * @param record 记录
     * @param key    字段名
     * @return 浮点数值
     */
    protected Double asDouble(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asDouble();
    }

    /**
     * 从 Neo4j 记录中读取整数。
     *
     * @param record 记录
     * @param key    字段名
     * @return 整数值
     */
    protected Integer asInteger(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asInt();
    }

    /**
     * 从 Neo4j 记录中读取布尔值。
     *
     * @param record 记录
     * @param key    字段名
     * @return 布尔值
     */
    protected Boolean asBoolean(Record record, String key) {
        return record.get(key).isNull() ? null : record.get(key).asBoolean();
    }

    /**
     * 判断字符串是否为空白。
     *
     * @param value 待判断字符串
     * @return 是否为空白
     */
    protected boolean hasText(String value) {
        return StringUtils.hasText(value);
    }

    /**
     * 渲染带参数值的 Cypher 日志文本。
     *
     * @param cypher     原始 Cypher
     * @param parameters 参数映射
     * @return 渲染后的日志文本
     */
    protected String renderCypher(String cypher, Map<String, Object> parameters) {
        String rendered = cypher;
        if (parameters == null || parameters.isEmpty()) {
            return rendered;
        }

        for (Map.Entry<String, Object> entry : parameters.entrySet()) {
            rendered = rendered.replace("$" + entry.getKey(), formatValue(entry.getValue()));
        }
        return rendered;
    }

    private String formatValue(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof Number || value instanceof Boolean) {
            return String.valueOf(value);
        }
        return "\"" + String.valueOf(value).replace("\"", "\\\"") + "\"";
    }
}
