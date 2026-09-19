package com.karmalearn.dto.cycle;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class StageRecordDto {

    @JsonProperty("stage_name")
    private String stageName;

    @JsonProperty("execution_type")
    private String executionType;

    private String status;

    @JsonProperty("started_at")
    private String startedAt;

    @JsonProperty("completed_at")
    private String completedAt;

    @JsonProperty("duration_ms")
    private Double durationMs;

    private Map<String, Object> details;
}
