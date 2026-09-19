package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AIFeedbackDto {

    private List<String> strengths;
    private List<String> weaknesses;

    @JsonProperty("topics_needing_practice")
    private List<String> topicsNeedingPractice;

    @JsonProperty("suggested_next_step")
    private String suggestedNextStep;

    private String summary;
}
