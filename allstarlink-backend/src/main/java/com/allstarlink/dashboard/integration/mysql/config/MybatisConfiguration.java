package com.allstarlink.dashboard.integration.mysql.config;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.context.annotation.Configuration;

@Configuration
@MapperScan("com.allstarlink.dashboard.domain")
public class MybatisConfiguration {
}
