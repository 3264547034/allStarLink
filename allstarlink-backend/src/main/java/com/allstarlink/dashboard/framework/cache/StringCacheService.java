package com.allstarlink.dashboard.framework.cache;

import java.time.Duration;

/**
 * String cache service contract.
 *
 * <p>Expose only the Redis string operations that the current project needs now.</p>
 *
 * @author Melody
 */
public interface StringCacheService {

    /**
     * Write a string cache value.
     *
     * @param key business key
     * @param value cache value
     */
    void set(String key, Object value);

    /**
     * Write a string cache value with TTL.
     *
     * @param key business key
     * @param value cache value
     * @param timeout ttl
     */
    void set(String key, Object value, Duration timeout);

    /**
     * Read a string cache value.
     *
     * @param key business key
     * @return cache value
     */
    String get(String key);

    /**
     * Read a cache value and convert it to the target type.
     *
     * @param key business key
     * @param targetType target type
     * @param <T> generic type
     * @return converted cache value
     */
    <T> T get(String key, Class<T> targetType);

    /**
     * Delete a cache value.
     *
     * @param key business key
     * @return whether the delete succeeded
     */
    boolean delete(String key);

    /**
     * Set the TTL of an existing cache value.
     *
     * @param key business key
     * @param timeout ttl
     * @return whether the ttl update succeeded
     */
    boolean expire(String key, Duration timeout);

    /**
     * Check whether a cache key exists.
     *
     * @param key business key
     * @return whether the cache key exists
     */
    boolean hasKey(String key);
}
