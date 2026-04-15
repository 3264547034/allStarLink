package com.allstarlink.dashboard.framework.cache;

import cn.hutool.core.util.StrUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;
import org.springframework.util.Assert;

/**
 * Unified Redis key builder.
 *
 * <p>Keep StringRedisTemplate and Redisson on the same key naming rule.</p>
 *
 * @author Codex
 */
@Component
@RequiredArgsConstructor
public class RedisKeyManager {

    private final RedisCacheProperties redisCacheProperties;

    /**
     * Build the final Redis key.
     *
     * @param key business key
     * @return final Redis key
     */
    public String buildKey(String key) {
        // 1. Validate the business key.
        Assert.isTrue(StrUtil.isNotBlank(key), "Redis key must not be blank");

        // 2. Append the shared prefix and return the full key.
        return StrUtil.concat(true, redisCacheProperties.getPrefix(), key);
    }
}
