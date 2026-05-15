package com.allstarlink.dashboard.module.metric.model.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;
import java.util.Map;

/**
 * SQL 预览响应。
 *
 * @author Melody
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class SqlPreviewResponse {

    /**
     * 是否合法。
     */
    private boolean valid;

    /**
     * 错误信息（不合法时返回）。
     */
    private String errorMessage;

    /**
     * 字段列表。
     */
    private List<ColumnInfo> columns;

    /**
     * 示例数据（最多 10 条）。
     */
    private List<Map<String, Object>> sampleData;

    /**
     * 字段信息。
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class ColumnInfo {

        /**
         * 字段名。
         */
        private String name;

        /**
         * 示例值（用于类型推断展示）。
         */
        private Object sampleValue;

        /**
         * 是否可能为数值类型（用于推荐指标字段）。
         */
        private boolean numeric;
    }
}
