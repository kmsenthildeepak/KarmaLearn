package com.karmalearn.dto.assessment;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentQuestionDto {

    @JsonProperty("question_id")
    private String questionId;

    private String question;
    private List<String> options;

    @JsonProperty("correct_option")
    private Integer correctOption;

    private String competency;
    private String subcompetency;
    private String difficulty;

    @Builder.Default
    private Double weight = 1.0;

    private String explanation;
}
