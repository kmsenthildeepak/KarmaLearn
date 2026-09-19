package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "assessment_answers", indexes = {
    @Index(name = "idx_ans_asm_q", columnList = "assessmentId, questionId")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentAnswer {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 64)
    private String assessmentId;

    @Column(nullable = false, length = 64)
    private String learnerId;

    @Column(nullable = false, length = 64)
    private String questionId;

    private Integer selectedOption;

    private Integer correctOption;

    private Boolean isCorrect;

    @Column(nullable = false)
    private LocalDateTime answeredAt;

    @PrePersist
    protected void onCreate() {
        this.answeredAt = LocalDateTime.now();
    }
}
