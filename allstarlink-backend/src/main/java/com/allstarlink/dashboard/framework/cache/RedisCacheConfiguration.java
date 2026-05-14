package com.allstarlink.dashboard.framework.cache;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Configuration;

/**
 * Redis cache configuration.
 *
 * <p>Register the base configuration objects required by the cache layer.</p>
 *
 * @author Melody
 */
@Configuration
@EnableConfigurationProperties(RedisCacheProperties.class)
public class RedisCacheConfiguration {
}
