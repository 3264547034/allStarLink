package com.allstarlink.dashboard.integration.mysql.config;

import com.baomidou.mybatisplus.annotation.DbType;
import com.baomidou.mybatisplus.core.handlers.MetaObjectHandler;
import com.baomidou.mybatisplus.extension.plugins.MybatisPlusInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.PaginationInnerInterceptor;
import com.allstarlink.dashboard.framework.database.MyMetaObjectHandler;
import org.apache.ibatis.annotations.Mapper;
import org.springframework.context.annotation.Bean;
import org.mybatis.spring.annotation.MapperScan;
import org.springframework.context.annotation.Configuration;

/**
 * MyBatis 与 MyBatis-Plus 配置。
 *
 * <p>仅扫描显式标注 {@link Mapper} 的 Mapper 接口，避免把 Repository 接口误注册为 Mapper Bean。</p>
 *
 * @author Melody
 */
@Configuration
@MapperScan(basePackages = "com.allstarlink.dashboard.module", annotationClass = Mapper.class)
public class MybatisConfiguration {

    /**
     * 注册 MyBatis-Plus 拦截器。
     *
     * @return MyBatis-Plus 拦截器
     */
    @Bean
    public MybatisPlusInterceptor mybatisPlusInterceptor() {
        MybatisPlusInterceptor interceptor = new MybatisPlusInterceptor();
        interceptor.addInnerInterceptor(new PaginationInnerInterceptor(DbType.MYSQL));
        return interceptor;
    }

    /**
     * 注册自动填充处理器。
     *
     * @return 元数据自动填充处理器
     */
    @Bean
    public MetaObjectHandler myMetaObjectHandler() {
        return new MyMetaObjectHandler();
    }
}
