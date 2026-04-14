package com.allstarlink.dashboard.framework.convention;

import lombok.Data;

import java.util.Collections;
import java.util.List;

@Data
public class PageResponse<T> {

    private long pageNo;

    private long pageSize;

    private long total;

    private List<T> records;

    public static <T> PageResponse<T> empty(long pageNo, long pageSize) {
        PageResponse<T> response = new PageResponse<T>();
        response.setPageNo(pageNo);
        response.setPageSize(pageSize);
        response.setTotal(0L);
        response.setRecords(Collections.<T>emptyList());
        return response;
    }
}
