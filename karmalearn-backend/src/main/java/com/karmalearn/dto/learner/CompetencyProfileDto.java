package com.karmalearn.dto.learner;

import lombok.*;
import java.time.LocalDateTime;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyProfileDto {
    private String competency;
    private Double score;
    private LocalDateTime updatedAt;
}
