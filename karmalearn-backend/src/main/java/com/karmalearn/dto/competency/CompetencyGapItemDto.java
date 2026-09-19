package com.karmalearn.dto.competency;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyGapItemDto {

    private String competency;

    @JsonProperty("current_score")
    private Double currentScore;

    @JsonProperty("required_score")
    private Double requiredScore;

    private Double gap;
    private String priority;

    @JsonProperty("role_importance")
    private Double roleImportance;
}
