package com.allstarlink.dashboard.module.dataSource.JdbcQuery.executor;

import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryResult;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.SqlSafetyValidator;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.jdbc.core.ResultSetExtractor;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

import java.util.Collections;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class MysqlJdbcQueryExecutorTest {

    @Mock
    private NamedParameterJdbcTemplate jdbcTemplate;

    @Test
    void shouldAppendPaginationSqlAndParams() {
        // 1. 准备分页查询请求和目标数据源上下文。
        MysqlJdbcQueryExecutor executor = new MysqlJdbcQueryExecutor(new SqlSafetyValidator());
        QueryRequest request = new QueryRequest();
        request.setSchemaId(300L);
        request.setSql("select id, name from demo");
        request.setParams(Collections.<String, Object>singletonMap("name", "Melody"));
        request.setPageNo(2);
        request.setPageSize(10);
        JdbcQueryContext context = new JdbcQueryContext();
        context.setSchemaId(300L);
        context.setJdbcTemplate(jdbcTemplate);
        context.setEngineType(com.allstarlink.dashboard.module.meta.enums.EngineType.MYSQL);

        when(jdbcTemplate.query(anyString(), anyMap(), any(ResultSetExtractor.class)))
                .thenReturn(Collections.<Map<String, Object>>emptyList());

        // 2. 执行查询，触发分页 SQL 和参数拼装。
        QueryResult result = executor.execute(request, context);

        // 3. 校验底层模板收到的 SQL 和分页参数是否符合预期。
        ArgumentCaptor<String> sqlCaptor = ArgumentCaptor.forClass(String.class);
        ArgumentCaptor<Map> paramsCaptor = ArgumentCaptor.forClass(Map.class);
        verify(jdbcTemplate).query(sqlCaptor.capture(), paramsCaptor.capture(), any(ResultSetExtractor.class));
        assertEquals("SELECT * FROM (select id, name from demo) jdbc_query_page_tmp LIMIT :_pageSize OFFSET :_offset",
                sqlCaptor.getValue());
        assertEquals("Melody", paramsCaptor.getValue().get("name"));
        assertEquals(10, paramsCaptor.getValue().get("_pageSize"));
        assertEquals(10, paramsCaptor.getValue().get("_offset"));
        assertEquals(0L, result.getRowCount());
        assertTrue(result.getRows().isEmpty());
    }
}
