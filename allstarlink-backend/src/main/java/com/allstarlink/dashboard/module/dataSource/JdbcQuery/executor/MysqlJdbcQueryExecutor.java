package com.allstarlink.dashboard.module.dataSource.JdbcQuery.executor;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryColumn;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.SqlSafetyValidator;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import org.springframework.jdbc.core.ResultSetExtractor;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * MySQL 查询执行器。
 *
 * @author Codex
 */
@Component
public class MysqlJdbcQueryExecutor extends AbstractJdbcQueryExecutor {

    private final NamedParameterJdbcTemplate namedParameterJdbcTemplate;

    public MysqlJdbcQueryExecutor(NamedParameterJdbcTemplate namedParameterJdbcTemplate,
                                  SqlSafetyValidator sqlSafetyValidator) {
        super(sqlSafetyValidator);
        this.namedParameterJdbcTemplate = namedParameterJdbcTemplate;
    }

    @Override
    public EngineType supportType() {
        return EngineType.MYSQL;
    }

    @Override
    protected QueryResult doExecute(QueryRequest request) {
        // 1. 先准备统一结果对象和列定义容器，供后续结果集映射复用。
        QueryResult queryResult = new QueryResult();
        List<QueryColumn> columns = new ArrayList<QueryColumn>();
        String executableSql = buildExecutableSql(request);

        // 2. 使用命名参数模板执行 SQL，并在遍历结果集时同步提取列元信息和行数据。
        List<Map<String, Object>> rows = namedParameterJdbcTemplate.query(
                executableSql,
                buildExecutableParams(request),
                new QueryResultSetExtractor(columns)
        );

        // 3. 将列定义和行数据封装为统一结果对象，交由父类补齐统计信息。
        queryResult.setColumns(columns);
        queryResult.setRows(rows);
        return queryResult;
    }

    private String buildExecutableSql(QueryRequest request) {
        // 1. 未传分页参数时，直接执行原始 SQL，保持现有行为不变。
        if (request.getPageNo() == null || request.getPageSize() == null) {
            return request.getSql();
        }

        // 2. 传入分页参数时，在外层包裹子查询并统一追加 limit/offset，避免直接改写原 SQL 结构。
        return "SELECT * FROM (" + request.getSql() + ") jdbc_query_page_tmp LIMIT :_pageSize OFFSET :_offset";
    }

    private Map<String, Object> buildExecutableParams(QueryRequest request) {
        // 1. 先复制调用方原始参数，避免在原对象上直接修改。
        Map<String, Object> executableParams = new HashMap<String, Object>(getSafeParams(request));
        if (request.getPageNo() == null || request.getPageSize() == null) {
            return executableParams;
        }

        // 2. 追加分页所需的 limit 和 offset 参数，统一交给命名参数模板执行。
        executableParams.put("_pageSize", request.getPageSize());
        executableParams.put("_offset", (request.getPageNo() - 1) * request.getPageSize());
        return executableParams;
    }

    private static class QueryResultSetExtractor implements ResultSetExtractor<List<Map<String, Object>>> {

        private final List<QueryColumn> columns;

        private QueryResultSetExtractor(List<QueryColumn> columns) {
            this.columns = columns;
        }

        @Override
        public List<Map<String, Object>> extractData(ResultSet resultSet) throws SQLException {
            // 1. 初始化行结果容器，并读取当前结果集的元数据描述。
            List<Map<String, Object>> rows = new ArrayList<Map<String, Object>>();
            ResultSetMetaData metaData = resultSet.getMetaData();
            int columnCount = metaData.getColumnCount();

            // 2. 首次提取列定义，统一保留列名和 JDBC 类型，方便后续动态渲染。
            if (columns.isEmpty()) {
                for (int i = 1; i <= columnCount; i++) {
                    columns.add(new QueryColumn(metaData.getColumnLabel(i), metaData.getColumnTypeName(i)));
                }
            }

            // 3. 逐行读取查询结果，并按列标签顺序组装为统一 Map 结构。
            while (resultSet.next()) {
                Map<String, Object> row = new LinkedHashMap<String, Object>(columnCount);
                for (int i = 1; i <= columnCount; i++) {
                    row.put(metaData.getColumnLabel(i), resultSet.getObject(i));
                }
                rows.add(row);
            }
            return rows;
        }
    }
}
