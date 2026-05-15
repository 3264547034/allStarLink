package com.allstarlink.dashboard.module.metric.model.request;

import lombok.Data;

import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotNull;

/**
 * SQL 预览请求。
 *
 * @author Melody
 */
@Data
public class SqlPreviewRequest {

    /**
     * 数据源 ID。
     */
    @NotNull(message = "数据源不能为空")
    private Long schemaId;

    /**
     * SQL 文本。
     */
    @NotBlank(message = "SQL 不能为空")
    private String sql;
}
