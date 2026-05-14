package com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain;

import lombok.Data;

import java.util.List;
import java.util.Map;

/**
 * 统一查询结果。
 *
 * @author Melody
 */
@Data
public class QueryResult {

    /**
     * 结果列定义。
     */
    private List<QueryColumn> columns;

    /**
     * 行数据。
     */
    private List<Map<String, Object>> rows;

    /**
     * 返回行数。
     */
    private Long rowCount;
}
