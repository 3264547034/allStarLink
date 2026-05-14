package com.allstarlink.dashboard.module.dashboard.model.response;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/**
 * 指标看板详情响应。
 *
 * @author Melody
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class DashboardDetailResponse {

    private Integer id;

    private String title;

    private String description;

    /**
     * 布局配置，已解析为 JSON 对象列表。
     */
    private Object dashbordConf;

    private Integer defaultFlag;

    private Integer creatorId;

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}