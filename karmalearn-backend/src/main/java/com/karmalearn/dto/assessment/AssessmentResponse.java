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
public class AssessmentResponse {

    @JsonProperty("assessment_id")
    private String assessmentId;

    private String role;
    private String department;

    @JsonProperty("total_questions")
    private Integer totalQuestions;

    private Map<String, Map<String, Integer>> blueprint;

    private List<AssessmentQuestionDto> questions;

    @JsonProperty("created_at")
    private String createdAt;
}
