package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.util.Collections;
import java.util.List;

/**
 * 指标模块 JSON 编解码工具。
 *
 * @author Melody
 */
@Component
public class MetricJsonCodec {

    private static final TypeReference<List<Long>> LONG_LIST_TYPE = new TypeReference<List<Long>>() {
    };

    private final ObjectMapper objectMapper;

    public MetricJsonCodec(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    public String toJson(Object value) {
        // 1. 空对象统一落空字符串，避免数据库中出现无意义的空 JSON 噪音值。
        if (value == null) {
            return null;
        }

        // 2. 其余场景统一走 Jackson 序列化，保证 JSON 存储格式一致。
        try {
            return objectMapper.writeValueAsString(value);
        } catch (JsonProcessingException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "json serialize failed");
        }
    }

    public List<Long> readLongList(String json) {
        // 1. 空字符串统一返回空集合，便于业务层做非空判断。
        if (StrUtil.isBlank(json)) {
            return Collections.emptyList();
        }

        // 2. 再按 Long 数组反序列化，保证数组字段使用统一类型。
        try {
            return objectMapper.readValue(json, LONG_LIST_TYPE);
        } catch (IOException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "long array deserialize failed");
        }
    }

    public <T> T readObject(String json, Class<T> clazz) {
        // 1. 空字符串统一返回 null，便于上层表达“未配置”。
        if (StrUtil.isBlank(json)) {
            return null;
        }

        // 2. 再按明确 DTO 类型反序列化，避免配置读取阶段继续依赖魔法值。
        try {
            return objectMapper.readValue(json, clazz);
        } catch (IOException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "json deserialize failed");
        }
    }

    public <T> T readObject(String json, TypeReference<T> typeReference) {
        // 1. 空字符串统一返回 null，便于上层以空配置语义处理。
        if (StrUtil.isBlank(json)) {
            return null;
        }

        // 2. 再按泛型类型反序列化，兼容列表等复杂配置结构。
        try {
            return objectMapper.readValue(json, typeReference);
        } catch (IOException exception) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "json deserialize failed");
        }
    }
}
