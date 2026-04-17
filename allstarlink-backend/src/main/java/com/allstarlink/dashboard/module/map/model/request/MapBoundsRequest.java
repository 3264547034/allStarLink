package com.allstarlink.dashboard.module.map.model.request;

import lombok.Data;

import javax.validation.constraints.DecimalMax;
import javax.validation.constraints.DecimalMin;
import javax.validation.constraints.Max;
import javax.validation.constraints.Min;
import javax.validation.constraints.NotNull;

@Data
public class MapBoundsRequest {

    @NotNull(message = "minLng is required")
    @DecimalMin(value = "-180.0", message = "minLng must be within -180 and 180")
    @DecimalMax(value = "180.0", message = "minLng must be within -180 and 180")
    private Double minLng;

    @NotNull(message = "maxLng is required")
    @DecimalMin(value = "-180.0", message = "maxLng must be within -180 and 180")
    @DecimalMax(value = "180.0", message = "maxLng must be within -180 and 180")
    private Double maxLng;

    @NotNull(message = "minLat is required")
    @DecimalMin(value = "-90.0", message = "minLat must be within -90 and 90")
    @DecimalMax(value = "90.0", message = "minLat must be within -90 and 90")
    private Double minLat;

    @NotNull(message = "maxLat is required")
    @DecimalMin(value = "-90.0", message = "maxLat must be within -90 and 90")
    @DecimalMax(value = "90.0", message = "maxLat must be within -90 and 90")
    private Double maxLat;

    @NotNull(message = "zoom is required")
    @Min(value = 1, message = "zoom must be greater than or equal to 1")
    @Max(value = 18, message = "zoom must be less than or equal to 18")
    private Integer zoom;

    private String source;

    private String onlineStatus;
}
