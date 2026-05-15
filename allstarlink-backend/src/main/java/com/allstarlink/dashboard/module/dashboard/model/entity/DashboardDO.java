package com.allstarlink.dashboard.module.dashboard.model.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 指标看板实体。
 *
 * @author Melody
 */
@Data
@TableName("data_dashbord")
public class DashboardDO {

    @TableId(type = IdType.AUTO)
    private Integer id;

    private String title;

    private String description;

    /**
     * 布局配置 JSON 字符串，存储 [{cardId, x, y, w, h, minW, minH, title}, ...]
     */
    private String dashbordConf;

    /**
     * 是否为默认看板：1=默认，0=非默认
     */
    private Integer defaultFlag;

    private Integer creatorId;

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}