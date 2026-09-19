package com.karmalearn.dto.learning;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearningRecommendAiRequest {

    private String role;
    private String department;
    private Map<String, Double> gaps;

    @JsonProperty("current_scores")
    private Map<String, Double> currentScores;

    @JsonProperty("completed_resource_ids")
    private List<String> completedResourceIds;

    @JsonProperty("preferred_max_duration_hours")
    private Double preferredMaxDurationHours;
}
