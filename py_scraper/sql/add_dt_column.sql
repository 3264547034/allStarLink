-- ============================================================
-- 为 ODS 表添加 dt 分区字段
-- dt 格式：YYYYMMDDHH (例如：2026050712)
-- ============================================================

-- 1. ods_asl_node_detail 添加 dt 字段
ALTER TABLE ods_asl_node_detail
ADD COLUMN dt INT(11) DEFAULT NULL COMMENT '分区字段 YYYYMMDDHH，与 batch_no 相同'
AFTER batch_no;

-- 2. ods_asl_node_online_list 添加 dt 字段
ALTER TABLE ods_asl_node_online_list
ADD COLUMN dt INT(11) DEFAULT NULL COMMENT '分区字段 YYYYMMDDHH，与 batch_no 相同'
AFTER batch_no;

-- 3. 为 dt 字段添加索引（可选，用于分区查询优化）
ALTER TABLE ods_asl_node_detail ADD INDEX idx_dt (dt);
ALTER TABLE ods_asl_node_online_list ADD INDEX idx_dt (dt);

-- 4. 验证字段是否添加成功
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    COLUMN_TYPE,
    COLUMN_COMMENT
FROM
    INFORMATION_SCHEMA.COLUMNS
WHERE
    TABLE_SCHEMA = 'allStarLink'
    AND TABLE_NAME IN ('ods_asl_node_detail', 'ods_asl_node_online_list')
    AND COLUMN_NAME = 'dt';
