package com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

/**
 * 查询结果列定义。
 *
 * @author Melody
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class QueryColumn {

    /**
     * 列名。
     */
    private String name;

    /**
     * JDBC 列类型名称。
     */
    private String type;
}
