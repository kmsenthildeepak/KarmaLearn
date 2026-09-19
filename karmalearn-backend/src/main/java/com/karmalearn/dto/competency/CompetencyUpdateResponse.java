package com.karmalearn.dto.competency;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyUpdateResponse {

    private String competency;

    @JsonProperty("previous_score")
    private Double previousScore;

    @JsonProperty("learning_gain")
    private Double learningGain;

    @JsonProperty("new_score")
    private Double newScore;

    @JsonProperty("model_name")
    private String modelName;

    @JsonProperty("gain_breakdown")
    private Map<String, Double> gainBreakdown;

    private String explanation;
}
