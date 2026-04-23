package com.allstarlink.dashboard.module.map.enums;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;

/**
 * 历史地图数据源枚举。
 */
public enum MapSourceEnum {

    ALLSTARLINK("allstarlink", "ALLSTARLINK", "allstarlink", "allstarlink"),

    AREDN("aredn", "AREDN", "Aredn", "aredn"),

    BRANDMEISTER("brandmeister", "BRANDMEISTER", "bm_device", "brandmeister");

    private final String code;

    private final String displayName;

    private final String neo4jNodeType;

    private final String filePrefix;

    MapSourceEnum(String code,
                  String displayName,
                  String neo4jNodeType,
                  String filePrefix) {
        this.code = code;
        this.displayName = displayName;
        this.neo4jNodeType = neo4jNodeType;
        this.filePrefix = filePrefix;
    }

    public String getCode() {
        return code;
    }

    public String getDisplayName() {
        return displayName;
    }

    public String getNeo4jNodeType() {
        return neo4jNodeType;
    }

    public String getFilePrefix() {
        return filePrefix;
    }

    /**
     * 根据路由标识解析数据源枚举。
     *
     * @param code 路由标识
     * @return 数据源枚举
     */
    public static MapSourceEnum fromCode(String code) {
        if (code == null || code.trim().isEmpty()) {
            throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "source 不能为空");
        }

        for (MapSourceEnum item : values()) {
            if (item.code.equalsIgnoreCase(code.trim())) {
                return item;
            }
        }
        throw new BusinessException(BaseErrorCode.VALIDATION_ERROR, "不支持的地图数据源: " + code);
    }
}
