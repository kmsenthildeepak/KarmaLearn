package com.karmalearn.dto.competency;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.time.LocalDateTime;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyHistoryDto {
    private String competency;

    @JsonProperty("previous_score")
    private Double previousScore;

    @JsonProperty("new_score")
    private Double newScore;

    private String source;
    private LocalDateTime timestamp;
}
