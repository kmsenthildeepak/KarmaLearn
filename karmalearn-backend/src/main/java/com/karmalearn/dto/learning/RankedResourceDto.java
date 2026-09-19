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
public class RankedResourceDto {

    private String id;
    private String source;
    private String title;
    private List<String> competencies;
    private List<String> modules;

    @JsonProperty("duration_hours")
    private Double durationHours;

    private String level;

    @JsonProperty("recommendation_score")
    private Double recommendationScore;

    @JsonProperty("matched_competency")
    private String matchedCompetency;

    private String priority;
    private String reason;

    @JsonProperty("score_breakdown")
    private Map<String, Double> scoreBreakdown;
}
