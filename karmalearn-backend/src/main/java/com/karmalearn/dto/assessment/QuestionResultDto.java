package com.karmalearn.dto.assessment;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
@JsonIgnoreProperties(ignoreUnknown = true)
public class QuestionResultDto {

    @JsonProperty("question_id")
    private String questionId;

    private String question;
    private java.util.List<String> options;

    @JsonProperty("user_answer")
    private Integer userAnswer;

    @JsonProperty("correct_option")
    private Integer correctOption;

    @JsonProperty("is_correct")
    private Boolean isCorrect;

    private String competency;
    private String subcompetency;
    private String difficulty;
    private Double weight;
    private String explanation;
}
