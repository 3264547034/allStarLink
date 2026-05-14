package com.allstarlink.dashboard.module.dataSource.JdbcQuery.executor;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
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
 * ClickHouse 查询执行器。
 *
 * @author Melody
 */
@Component
public class ClickHouseJdbcQueryExecutor extends AbstractJdbcQueryExecutor {

    public ClickHouseJdbcQueryExecutor(SqlSafetyValidator sqlSafetyValidator) {
        super(sqlSafetyValidator);
    }

    /**
     * 返回当前执行器支持的数据源引擎类型。
     *
     * @return 数据源引擎类型
     */
    @Override
    public EngineType supportType() {
        return EngineType.CLICKHOUSE;
    }

    /**
     * 执行 ClickHouse 查询。
     *
     * @param request 查询请求
     * @param context 查询上下文
     * @return 查询结果
     */
    @Override
    protected QueryResult doExecute(QueryRequest request, JdbcQueryContext context) {
        // 1. 先准备统一结果对象和列定义容器，供结果集抽取过程复用。
        QueryResult queryResult = new QueryResult();
        List<QueryColumn> columns = new ArrayList<QueryColumn>();
        String executableSql = buildExecutableSql(request);
        NamedParameterJdbcTemplate jdbcTemplate = context.getJdbcTemplate();

        // 2. 再执行 ClickHouse SQL，并在遍历结果集时同步抽取列元信息和行数据。
        List<Map<String, Object>> rows = jdbcTemplate.query(
                executableSql,
                buildExecutableParams(request),
                new QueryResultSetExtractor(columns)
        );

        // 3. 最后组装统一返回结果，保持不同引擎下的响应结构一致。
        queryResult.setColumns(columns);
        queryResult.setRows(rows);
        return queryResult;
    }

    private String buildExecutableSql(QueryRequest request) {
        // 1. 未传分页参数时，直接执行原始 SQL，保持调用方输入语义不变。
        if (request.getPageNo() == null || request.getPageSize() == null) {
            return request.getSql();
        }

        // 2. 传入分页参数时，在外层追加 ClickHouse 兼容的 limit/offset 包装，避免改写原始 SQL 主体。
        return "SELECT * FROM (" + request.getSql() + ") jdbc_query_page_tmp LIMIT :_pageSize OFFSET :_offset";
    }

    private Map<String, Object> buildExecutableParams(QueryRequest request) {
        // 1. 先复制原始命名参数，避免在请求对象上直接叠加分页参数。
        Map<String, Object> executableParams = new HashMap<String, Object>(getSafeParams(request));
        if (request.getPageNo() == null || request.getPageSize() == null) {
            return executableParams;
        }

        // 2. 再补充分页所需的 limit 和 offset 参数，统一交给命名参数模板执行。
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

            // 2. 首次抽取列定义，统一保留列名和 JDBC 类型，便于前端动态渲染。
            if (columns.isEmpty()) {
                for (int i = 1; i <= columnCount; i++) {
                    columns.add(new QueryColumn(metaData.getColumnLabel(i), metaData.getColumnTypeName(i)));
                }
            }

            // 3. 逐行读取查询结果，并按列标签顺序组装成统一 Map 结构。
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
