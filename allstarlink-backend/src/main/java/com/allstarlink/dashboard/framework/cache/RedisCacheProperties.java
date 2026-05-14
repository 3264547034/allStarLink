package com.allstarlink.dashboard.framework.cache;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Base Redis cache properties.
 *
 * <p>Use one shared key prefix to avoid hard-coded values in business code.</p>
 *
 * @author Melody
 */
@Data
@ConfigurationProperties(prefix = "framework.cache.redis")
public class RedisCacheProperties {

    /**
     * Shared Redis key prefix.
     */
    private String prefix = "allstarlink:";
}
