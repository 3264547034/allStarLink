package com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain;

import com.allstarlink.dashboard.module.meta.enums.EngineType;
import lombok.Data;

import java.util.Map;

/**
 * 统一查询请求。
 *
 * @author Melody
 */
@Data
public class QueryRequest {

    /**
     * 查询引擎类型。
     *
     * <p>该字段由服务层根据元数据源配置自动回填，调用方无需主动设置。</p>
     */
    private EngineType engineType;

    /**
     * 自定义 SQL。
     */
    private String sql;

    /**
     * 命名参数，可为空。
     */
    private Map<String, Object> params;

    /**
     * 页码，从 1 开始，可为空。
     */
    private Integer pageNo;

    /**
     * 每页大小，可为空。
     */
    private Integer pageSize;

    /**
     * 元数据源 ID。
     */
    private Long schemaId;
}
