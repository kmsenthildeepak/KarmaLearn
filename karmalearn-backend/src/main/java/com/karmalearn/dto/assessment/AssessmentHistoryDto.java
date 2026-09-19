package com.karmalearn.dto.assessment;

import lombok.*;
import java.time.LocalDateTime;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentHistoryDto {
    private String assessmentId;
    private String learnerId;
    private String role;
    private String status;
    private Double score;
    private Double maxScore;
    private Double accuracyPercent;
    private LocalDateTime createdAt;
    private LocalDateTime evaluatedAt;
}
