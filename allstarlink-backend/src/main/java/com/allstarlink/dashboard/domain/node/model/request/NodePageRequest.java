package com.allstarlink.dashboard.domain.node.model.request;

import lombok.Data;

import javax.validation.constraints.Max;
import javax.validation.constraints.Min;

@Data
public class NodePageRequest {

    @Min(value = 1, message = "pageNo must be greater than or equal to 1")
    private long pageNo = 1L;

    @Min(value = 1, message = "pageSize must be greater than or equal to 1")
    @Max(value = 100, message = "pageSize must be less than or equal to 100")
    private long pageSize = 20L;

    private String source;

    private String keyword;

    private String onlineStatus;

    private String country;

    private String city;

    private Boolean hasValidLocation;

    public long getOffset() {
        return (pageNo - 1) * pageSize;
    }
}
