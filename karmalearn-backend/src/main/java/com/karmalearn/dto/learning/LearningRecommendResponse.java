package com.karmalearn.dto.learning;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearningRecommendResponse {

    private String role;
    private String department;
    private String disclaimer;

    @JsonProperty("total_recommended_hours")
    private Double totalRecommendedHours;

    @JsonProperty("learning_paths")
    private List<CompetencyLearningPathDto> learningPaths;

    @JsonProperty("all_ranked_resources")
    private List<RankedResourceDto> allRankedResources;
}
