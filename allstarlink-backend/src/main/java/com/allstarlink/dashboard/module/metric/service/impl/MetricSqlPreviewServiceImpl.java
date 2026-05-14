package com.allstarlink.dashboard.module.metric.service.impl;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.support.JdbcQueryContextResolver;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.SqlSafetyValidator;
import com.allstarlink.dashboard.module.metric.model.request.SqlPreviewRequest;
import com.allstarlink.dashboard.module.metric.model.response.SqlPreviewResponse;
import com.allstarlink.dashboard.module.metric.model.response.SqlPreviewResponse.ColumnInfo;
import com.allstarlink.dashboard.module.metric.service.MetricSqlPreviewService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.ResultSetExtractor;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * SQL 指标预览服务实现。
 *
 * @author Melody
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class MetricSqlPreviewServiceImpl implements MetricSqlPreviewService {

    private static final int PREVIEW_ROW_COUNT = 10;

    private static final Pattern NUMERIC_PATTERN = Pattern.compile("^-?\\d+(\\.\\d+)?$");

    private final JdbcQueryContextResolver jdbcQueryContextResolver;

    private final SqlSafetyValidator sqlSafetyValidator;

    @Override
    public SqlPreviewResponse preview(SqlPreviewRequest request) {
        // 1. 先校验请求参数，确保数据源 ID 和 SQL 文本都已传入。
        if (request == null || request.getSchemaId() == null) {
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage("数据源不能为空")
                    .build();
        }
        if (!StringUtils.hasText(request.getSql())) {
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage("SQL 不能为空")
                    .build();
        }

        // 2. 再进行 SQL 安全校验，复用现有只读检查器，拦截非 SELECT 类危险操作。
        try {
            sqlSafetyValidator.validate(request.getSql());
        } catch (BusinessException e) {
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage(e.getMessage())
                    .build();
        }

        // 3. 解析查询上下文，获取目标数据源连接信息。
        JdbcQueryContext context;
        try {
            context = jdbcQueryContextResolver.resolveBySchemaId(request.getSchemaId());
        } catch (BusinessException e) {
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage("数据源配置错误: " + e.getMessage())
                    .build();
        }

        // 4. 执行 SQL 获取列信息和示例数据，使用统一结果集抽取器处理。
        try {
            List<ColumnInfo> columns = new ArrayList<>();
            List<Map<String, Object>> sampleData = new ArrayList<>();

            // 4.1 先查询 10 条数据，用于提取列定义和示例数据。
            String previewSql = buildPreviewSql(request.getSql(), PREVIEW_ROW_COUNT);
            context.getJdbcTemplate().query(previewSql, new PreviewResultSetExtractor(columns, sampleData));

            // 4.2 空结果集时返回空信息。
            if (columns.isEmpty()) {
                return SqlPreviewResponse.builder()
                        .valid(true)
                        .columns(Collections.emptyList())
                        .sampleData(Collections.emptyList())
                        .build();
            }

            log.info("SQL preview completed,previewSq={} schemaId={}, columnCount={}, rowCount={}",previewSql,
                    request.getSchemaId(), columns.size(), sampleData.size());

            return SqlPreviewResponse.builder()
                    .valid(true)
                    .columns(columns)
                    .sampleData(sampleData)
                    .build();

        } catch (BusinessException e) {
            // 5. 业务异常直接透传错误信息，帮助用户定位 SQL 编写问题。
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage(e.getMessage())
                    .build();
        } catch (DataAccessException e) {
            // 6. 数据访问异常提取根因消息，避免泄露底层实现细节。
            Throwable cause = e.getMostSpecificCause();
            String message = cause == null ? e.getMessage() : cause.getMessage();
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage("SQL 执行失败: " + message)
                    .build();
        } catch (Exception e) {
            // 7. 非预期异常统一兜底处理，确保接口始终返回合法响应。
            return SqlPreviewResponse.builder()
                    .valid(false)
                    .errorMessage("SQL 执行异常: " + e.getMessage())
                    .build();
        }
    }

    /**
     * 构造预览 SQL，在原始 SQL 外层包裹 LIMIT。
     */
    private String buildPreviewSql(String sql, int limit) {
        String trimmedSql = sql.trim();
        // 去除末尾分号，避免追加 LIMIT 后导致语法错误。
        if (trimmedSql.endsWith(";")) {
            trimmedSql = trimmedSql.substring(0, trimmedSql.length() - 1).trim();
        }
        String upperSql = trimmedSql.toUpperCase();

        // 1. ClickHouse 语法：支持 SAMPLE 关键字，需要特殊处理。
        if (upperSql.contains("SAMPLE")) {
            return trimmedSql + " LIMIT " + limit;
        }

        // 2. 处理已有的 LIMIT 子句，避免多层嵌套。
        //    仅当 LIMIT 不在子查询内时替换，否则跳过（由后续逻辑追加外层 LIMIT）。
        int limitIndex = upperSql.lastIndexOf("LIMIT");
        if (limitIndex > 0) {
            String afterLimit = trimmedSql.substring(limitIndex);
            if (!afterLimit.contains(")")) {
                return trimmedSql.substring(0, limitIndex).trim() + " LIMIT " + limit;
            }
        }

        // 3. 处理已有的 ORDER BY 子句。
        if (upperSql.contains("ORDER BY")) {
            return trimmedSql + " LIMIT " + limit;
        }

        // 4. 直接追加 LIMIT。
        return trimmedSql + " LIMIT " + limit;
    }

    /**
     * 预览查询结果集抽取器：同时提取列定义和行数据。
     */
    private static class PreviewResultSetExtractor implements ResultSetExtractor<Void> {

        private final List<ColumnInfo> columns;

        private final List<Map<String, Object>> sampleData;

        private PreviewResultSetExtractor(List<ColumnInfo> columns, List<Map<String, Object>> sampleData) {
            this.columns = columns;
            this.sampleData = sampleData;
        }

        @Override
        public Void extractData(ResultSet resultSet) throws SQLException {
            ResultSetMetaData metaData = resultSet.getMetaData();
            int columnCount = metaData.getColumnCount();

            // 1. 提取列定义（从 ResultSetMetaData 获取）。
            for (int i = 1; i <= columnCount; i++) {
                String columnLabel = metaData.getColumnLabel(i);

                // 2. 判断是否为数值类型（综合 JDBC 类型和样本值判断）。
                boolean numeric = isNumericColumn(metaData, i);

                columns.add(ColumnInfo.builder()
                        .name(columnLabel)
                        .sampleValue(null)  // 先占位，后续遍历行数据时填充
                        .numeric(numeric)
                        .build());
            }

            // 3. 读取行数据并填充样本值。
            int rowIndex = 0;
            while (resultSet.next() && rowIndex < PREVIEW_ROW_COUNT) {
                Map<String, Object> row = new LinkedHashMap<>(columnCount);
                for (int i = 1; i <= columnCount; i++) {
                    Object value = resultSet.getObject(i);
                    row.put(metaData.getColumnLabel(i), value);

                    // 填充第一行的样本值到列定义中。
                    if (rowIndex == 0) {
                        columns.get(i - 1).setSampleValue(value);

                        // 重新判断数值类型（基于样本值辅助判断）。
                        if (!columns.get(i - 1).isNumeric() && value != null) {
                            String valueStr = String.valueOf(value).trim();
                            if (NUMERIC_PATTERN.matcher(valueStr).matches()) {
                                columns.get(i - 1).setNumeric(true);
                            }
                        }
                    }
                }
                sampleData.add(row);
                rowIndex++;
            }

            return null;
        }

        /**
         * 判断列是否为数值类型：基于 JDBC 类型判断。
         */
        private boolean isNumericColumn(ResultSetMetaData metaData, int columnIndex) throws SQLException {
            int sqlType = metaData.getColumnType(columnIndex);
            return sqlType == java.sql.Types.INTEGER
                    || sqlType == java.sql.Types.BIGINT
                    || sqlType == java.sql.Types.SMALLINT
                    || sqlType == java.sql.Types.TINYINT
                    || sqlType == java.sql.Types.FLOAT
                    || sqlType == java.sql.Types.DOUBLE
                    || sqlType == java.sql.Types.DECIMAL
                    || sqlType == java.sql.Types.NUMERIC;
        }
    }
}
