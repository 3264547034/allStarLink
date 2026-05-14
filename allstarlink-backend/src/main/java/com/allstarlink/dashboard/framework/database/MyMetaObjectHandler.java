package com.allstarlink.dashboard.framework.database;

import com.baomidou.mybatisplus.core.handlers.MetaObjectHandler;
import org.apache.ibatis.reflection.MetaObject;

import java.time.LocalDateTime;

/**
 * MyBatis-Plus 元数据自动填充处理器。
 *
 * <p>当前项目统一处理常见审计字段，避免在业务代码中重复设置创建时间和更新时间。</p>
 *
 * @author Melody
 */
public class MyMetaObjectHandler implements MetaObjectHandler {

    /**
     * 新增时自动填充。
     *
     * @param metaObject 元数据对象
     */
    @Override
    public void insertFill(MetaObject metaObject) {
        // 1. 自动填充创建时间。
        strictInsertFill(metaObject, "createTime", LocalDateTime::now, LocalDateTime.class);

        // 2. 自动填充更新时间。
        strictInsertFill(metaObject, "updateTime", LocalDateTime::now, LocalDateTime.class);
    }

    /**
     * 更新时自动填充。
     *
     * @param metaObject 元数据对象
     */
    @Override
    public void updateFill(MetaObject metaObject) {
        // 1. 自动刷新更新时间。
        strictUpdateFill(metaObject, "updateTime", LocalDateTime::now, LocalDateTime.class);
    }
}
