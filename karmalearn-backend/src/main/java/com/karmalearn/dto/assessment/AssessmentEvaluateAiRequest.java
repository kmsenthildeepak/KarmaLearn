package com.karmalearn.dto.assessment;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentEvaluateAiRequest {

    @JsonProperty("assessment_id")
    private String assessmentId;

    private Map<String, Integer> answers;

    private List<AssessmentQuestionDto> questions;
}
