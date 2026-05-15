package com.allstarlink.dashboard.module.dashboard.model.request;

import lombok.Data;

import javax.validation.constraints.NotBlank;

/**
 * 指标看板保存请求。
 *
 * @author Melody
 */
@Data
public class DashboardSaveRequest {

    @NotBlank(message = "title cannot be blank")
    private String title;

    private String description;

    /**
     * 布局配置 JSON 字符串。
     */
    private String dashbordConf;

    /**
     * 是否为默认看板：1=默认，0=非默认
     */
    private Integer defaultFlag;
}