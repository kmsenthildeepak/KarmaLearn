package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "assessment_sessions", indexes = {
    @Index(name = "idx_assessment_id", columnList = "assessmentId", unique = true),
    @Index(name = "idx_asm_learner_id", columnList = "learnerId")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentSession {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 64)
    private String assessmentId;

    @Column(nullable = false, length = 64)
    private String learnerId;

    @Column(nullable = false, length = 128)
    private String role;

    @Column(nullable = false, length = 128)
    private String department;

    @Column(nullable = false)
    private Integer totalQuestions;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String blueprintJson;

    private Double score;

    private Double maxScore;

    private Double accuracyPercent;

    @Column(length = 32)
    private String status; // GENERATED, EVALUATED

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    private LocalDateTime evaluatedAt;

    @PrePersist
    protected void onCreate() {
        this.createdAt = LocalDateTime.now();
        if (this.status == null) {
            this.status = "GENERATED";
        }
    }
}
