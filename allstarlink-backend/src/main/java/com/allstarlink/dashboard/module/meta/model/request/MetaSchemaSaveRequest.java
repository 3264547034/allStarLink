package com.allstarlink.dashboard.module.meta.model.request;

import com.allstarlink.dashboard.module.meta.model.dto.MetaSchemaConfigDto;
import lombok.Data;

import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotNull;

/**
 * 元数据源保存请求。
 *
 * @author Melody
 */
@Data
public class MetaSchemaSaveRequest {

    @NotBlank(message = "数据源英文名称不能为空")
    private String name;

    private String nameZh;

    @NotBlank(message = "数据源引擎不能为空")
    private String engine;

    @NotNull(message = "数据源连接配置不能为空")
    private MetaSchemaConfigDto schemaConfig;

    @NotNull(message = "数据源状态不能为空")
    private Integer status;
}
