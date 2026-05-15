package com.allstarlink.dashboard.module.maptile.dao.mapper;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/**
 * Neo4j 拓扑构建任务日志 Mapper。
 * <p>
 * neo4j_topology_task 记录了每个批次的图数据构建结果（SUCCESS/FAILED），
 * 用于替代从 Neo4j 全表扫描查询可用批次。
 */
@Mapper
public interface Neo4jTopologyTaskMapper {

    /**
     * 查询指定数据源、任务名和时间范围内构建成功的批次号列表。
     *
     * @param source       数据源编码（allstarlink / aredn / brandmeister）
     * @param name         任务名称（node_topology / online_snapshot / graph_sync_talkgroup）
     * @param startBatchNo 起始批次号（含）
     * @param endBatchNo   结束批次号（含）
     * @return 构建成功的批次号列表
     */
    List<String> selectSuccessBatchNos(@Param("source") String source,
                                       @Param("name") String name,
                                       @Param("startBatchNo") Long startBatchNo,
                                       @Param("endBatchNo") Long endBatchNo);
}
