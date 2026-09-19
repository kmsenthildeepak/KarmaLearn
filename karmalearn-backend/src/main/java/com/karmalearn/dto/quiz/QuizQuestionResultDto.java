package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizQuestionResultDto {

    @JsonProperty("question_id")
    private String questionId;

    private String question;

    @JsonProperty("user_answer")
    private Integer userAnswer;

    @JsonProperty("correct_option")
    private Integer correctOption;

    @JsonProperty("is_correct")
    private Boolean isCorrect;

    private String competency;
    private String topic;
    private String difficulty;
    private String explanation;

    @JsonProperty("source_chunk_ids")
    private List<String> sourceChunkIds;

    @JsonProperty("page_or_slide")
    private Integer pageOrSlide;
}
