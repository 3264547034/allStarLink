package com.allstarlink.dashboard.module.dataSource.JdbcQuery.support;

import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcDataSourceMetaDto;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.JdbcQueryContext;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.domain.QueryRequest;
import com.allstarlink.dashboard.module.dataSource.JdbcQuery.util.JdbcQueryErrorCode;
import com.allstarlink.dashboard.module.meta.dao.mapper.MetaSchemaMapper;
import com.allstarlink.dashboard.module.meta.enums.EngineType;
import com.allstarlink.dashboard.module.meta.model.entity.MetaSchemaDO;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

import java.util.Locale;

/**
 * JDBC 查询上下文解析器。
 *
 * @author Melody
 */
@Component
public class JdbcQueryContextResolver {

    private final MetaSchemaMapper metaSchemaMapper;

    private final ExternalJdbcResourceManager externalJdbcResourceManager;

    public JdbcQueryContextResolver(MetaSchemaMapper metaSchemaMapper,
                                    ExternalJdbcResourceManager externalJdbcResourceManager) {
        this.metaSchemaMapper = metaSchemaMapper;
        this.externalJdbcResourceManager = externalJdbcResourceManager;
    }

    /**
     * 解析查询上下文。
     *
     * @param request 查询请求
     * @return 查询上下文
     */
    public JdbcQueryContext resolve(QueryRequest request) {
        if (request == null || request.getSchemaId() == null) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "schemaId 不能为空");
        }
        return resolveBySchemaId(request.getSchemaId());
    }

    /**
     * 根据数据源 ID 解析查询上下文。
     *
     * @param schemaId 数据源 ID
     * @return 查询上下文
     */
    public JdbcQueryContext resolveBySchemaId(Long schemaId) {
        // 1. 先查询对应的元数据源配置。
        if (schemaId == null) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_REQUEST, "schemaId 不能为空");
        }
        MetaSchemaDO schema = metaSchemaMapper.selectById(schemaId);
        if (schema == null) {
            throw new BusinessException(JdbcQueryErrorCode.DATA_SOURCE_NOT_FOUND, "未找到对应的数据源: " + schemaId);
        }

        // 2. 再校验数据源状态和引擎配置，并转换为查询专用 DTO，收敛持久化对象边界。
        if (schema.getStatus() == null || schema.getStatus().intValue() != 1) {
            throw new BusinessException(JdbcQueryErrorCode.DATA_SOURCE_DISABLED, "数据源未启用: " + schemaId);
        }
        JdbcDataSourceMetaDto dataSourceMeta = buildDataSourceMeta(schema);

        // 3. 最后获取目标数据源查询模板，并组装统一查询上下文返回给服务层。
        NamedParameterJdbcTemplate jdbcTemplate = externalJdbcResourceManager.getJdbcTemplate(dataSourceMeta);
        JdbcQueryContext context = new JdbcQueryContext();
        context.setSchemaId(dataSourceMeta.getSchemaId());
        context.setEngineType(dataSourceMeta.getEngineType());
        context.setDataSourceMeta(dataSourceMeta);
        context.setJdbcTemplate(jdbcTemplate);
        return context;
    }

    private JdbcDataSourceMetaDto buildDataSourceMeta(MetaSchemaDO schema) {
        // 1. 先解析并校验引擎配置，确保 DTO 中只保留可执行查询所需信息。
        JdbcDataSourceMetaDto dataSourceMeta = new JdbcDataSourceMetaDto();
        dataSourceMeta.setSchemaId(schema.getId());
        dataSourceMeta.setSchemaName(schema.getName());
        dataSourceMeta.setEngineType(parseEngineType(schema.getEngine()));
        dataSourceMeta.setStatus(schema.getStatus());
        dataSourceMeta.setConf(schema.getConf());
        return dataSourceMeta;
    }

    private EngineType parseEngineType(String engine) {
        // 1. 引擎配置不能为空，否则无法进行执行器路由。
        if (!StringUtils.hasText(engine)) {
            throw new BusinessException(JdbcQueryErrorCode.INVALID_DATA_SOURCE_CONFIG, "数据源 engine 配置不能为空");
        }

        // 2. 将字符串引擎配置转换为枚举，非法值统一收敛为受控业务异常。
        try {
            return EngineType.valueOf(engine.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(JdbcQueryErrorCode.UNSUPPORTED_ENGINE, "暂不支持的数据源引擎: " + engine);
        }
    }
}
