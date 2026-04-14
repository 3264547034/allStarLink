package com.allstarlink.dashboard.framework.convention;

import lombok.Data;
import lombok.experimental.Accessors;

import java.io.Serializable;

@Data
@Accessors(chain = true)
public class Result<T> implements Serializable {

    public static final String SUCCESS_CODE = "0";

    private String code;

    private String message;

    private T data;
}
