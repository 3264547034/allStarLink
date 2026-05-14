package com.allstarlink.dashboard.module.dashboard.model.response;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/**
 * 指标看板列表项响应。
 *
 * @author Melody
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class DashboardListItemResponse {

    private Integer id;

    private String title;

    private String description;

    private Integer defaultFlag;

    private String dashbordConf;

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}