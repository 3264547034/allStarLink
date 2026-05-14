package com.allstarlink.dashboard.module.meta.model.response;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * 元数据同步结果对象。
 *
 * @author Melody
 */
@Data
public class MetaSyncResponse {

    private Long schemaId;
    private String schemaName;
    private Long tableInserted;
    private Long tableUpdated;
    private Long tableDeleted;
    private Long fieldInserted;
    private Long fieldUpdated;
    private Long fieldDeleted;
    private LocalDateTime syncTime;

    /**
     * 表新增计数加一。
     */
    public void increaseTableInserted() {
        this.tableInserted = this.tableInserted + 1L;
    }

    /**
     * 表更新计数加一。
     */
    public void increaseTableUpdated() {
        this.tableUpdated = this.tableUpdated + 1L;
    }

    /**
     * 表删除计数加一。
     */
    public void increaseTableDeleted() {
        this.tableDeleted = this.tableDeleted + 1L;
    }

    /**
     * 字段新增计数加一。
     */
    public void increaseFieldInserted() {
        this.fieldInserted = this.fieldInserted + 1L;
    }

    /**
     * 字段更新计数加一。
     */
    public void increaseFieldUpdated() {
        this.fieldUpdated = this.fieldUpdated + 1L;
    }

    /**
     * 字段删除计数加一。
     */
    public void increaseFieldDeleted() {
        this.fieldDeleted = this.fieldDeleted + 1L;
    }

    /**
     * 累加字段删除计数。
     *
     * @param count 增量
     */
    public void increaseFieldDeleted(long count) {
        this.fieldDeleted = this.fieldDeleted + count;
    }
}
