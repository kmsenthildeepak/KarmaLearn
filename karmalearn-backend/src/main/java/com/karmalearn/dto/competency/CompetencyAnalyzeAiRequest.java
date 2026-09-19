package com.karmalearn.dto.competency;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyAnalyzeAiRequest {

    private String role;

    @JsonProperty("current_scores")
    private Map<String, Double> currentScores;

    @JsonProperty("required_scores")
    private Map<String, Double> requiredScores;
}
