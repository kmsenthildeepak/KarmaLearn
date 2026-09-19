package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizMCQDto {

    @JsonProperty("question_id")
    private String questionId;

    private String question;
    private List<String> options;

    @JsonProperty("correct_option")
    private Integer correctOption;

    private String difficulty;
    private String competency;
    private String topic;
    private String explanation;

    @JsonProperty("source_chunk_ids")
    private List<String> sourceChunkIds;

    @JsonProperty("page_or_slide")
    private Integer pageOrSlide;

    @JsonProperty("source_quote")
    private String sourceQuote;
}
