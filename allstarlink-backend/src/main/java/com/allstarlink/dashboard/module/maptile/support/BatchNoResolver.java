package com.allstarlink.dashboard.module.maptile.support;

import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/**
 * 小时级批次号解析器。
 */
@Component
public class BatchNoResolver {

    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyyMMddHH");

    /**
     * 计算上一小时的批次号。
     *
     * @return 例如 2026041710
     */
    public String resolvePreviousHourBatchNo() {
        return LocalDateTime.now().minusHours(1).format(FORMATTER);
    }
}
