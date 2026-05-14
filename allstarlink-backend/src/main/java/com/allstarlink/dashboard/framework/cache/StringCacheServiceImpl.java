package com.allstarlink.dashboard.framework.cache;

import cn.hutool.core.convert.Convert;
import cn.hutool.core.util.BooleanUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.util.Assert;

import java.time.Duration;

/**
 * String cache service implementation.
 *
 * <p>Use StringRedisTemplate to provide the basic string cache operations.</p>
 *
 * @author Melody
 */
@Service
@RequiredArgsConstructor
public class StringCacheServiceImpl implements StringCacheService {

    private final StringRedisTemplate stringRedisTemplate;

    private final RedisKeyManager redisKeyManager;

    /**
     * {@inheritDoc}
     */
    @Override
    public void set(String key, Object value) {
        // 1. Validate input before writing.
        Assert.notNull(value, "Redis value must not be null");

        // 2. Build the final Redis key.
        String redisKey = redisKeyManager.buildKey(key);

        // 3. Write the string value.
        stringRedisTemplate.opsForValue().set(redisKey, Convert.toStr(value));
    }

    /**
     * {@inheritDoc}
     */
    @Override
    public void set(String key, Object value, Duration timeout) {
        // 1. Validate input and ttl.
        Assert.notNull(value, "Redis value must not be null");
        Assert.notNull(timeout, "Redis timeout must not be null");
        Assert.isTrue(!timeout.isNegative() && !timeout.isZero(), "Redis timeout must be greater than zero");

        // 2. Build the final Redis key.
        String redisKey = redisKeyManager.buildKey(key);

        // 3. Write the string value with ttl.
        stringRedisTemplate.opsForValue().set(redisKey, Convert.toStr(value), timeout);
    }

    /**
     * {@inheritDoc}
     */
    @Override
    public String get(String key) {
        // 1. Build the final Redis key.
        String redisKey = redisKeyManager.buildKey(key);

        // 2. Read and return the string value.
        return stringRedisTemplate.opsForValue().get(redisKey);
    }

    /**
     * {@inheritDoc}
     */
    @Override
    public <T> T get(String key, Class<T> targetType) {
        // 1. Validate the target type.
        Assert.notNull(targetType, "Redis targetType must not be null");

        // 2. Read the raw string value.
        String cacheValue = get(key);

        // 3. Convert the string value to the target type.
        return Convert.convert(targetType, cacheValue);
    }

    /**
     * {@inheritDoc}
     */
    @Override
    public boolean delete(String key) {
        // 1. Build the final Redis key.
        String redisKey = redisKeyManager.buildKey(key);

        // 2. Delete the key and return the result.
        return BooleanUtil.isTrue(stringRedisTemplate.delete(redisKey));
    }

    /**
     * {@inheritDoc}
     */
    @Override
    public boolean expire(String key, Duration timeout) {
        // 1. Validate the ttl.
        Assert.notNull(timeout, "Redis timeout must not be null");
        Assert.isTrue(!timeout.isNegative() && !timeout.isZero(), "Redis timeout must be greater than zero");

        // 2. Build the final Redis key.
        String redisKey = redisKeyManager.buildKey(key);

        // 3. Set the ttl and return the result.
        return BooleanUtil.isTrue(stringRedisTemplate.expire(redisKey, timeout));
    }

    /**
     * {@inheritDoc}
     */
    @Override
    public boolean hasKey(String key) {
        // 1. Build the final Redis key.
        String redisKey = redisKeyManager.buildKey(key);

        // 2. Check whether the key exists.
        return BooleanUtil.isTrue(stringRedisTemplate.hasKey(redisKey));
    }
}
