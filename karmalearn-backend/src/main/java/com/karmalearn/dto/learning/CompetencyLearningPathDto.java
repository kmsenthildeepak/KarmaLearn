package com.karmalearn.dto.learning;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyLearningPathDto {

    private String competency;
    private String priority;

    @JsonProperty("estimated_learning_time_hours")
    private Double estimatedLearningTimeHours;

    @JsonProperty("modules_summary")
    private List<String> modulesSummary;

    private List<RankedResourceDto> resources;
}
