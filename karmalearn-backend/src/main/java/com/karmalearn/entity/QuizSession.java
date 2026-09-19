package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "quiz_sessions", indexes = {
    @Index(name = "idx_quiz_id", columnList = "quizId", unique = true),
    @Index(name = "idx_quiz_learner", columnList = "learnerId")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizSession {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 64)
    private String quizId;

    @Column(length = 64)
    private String documentId;

    @Column(length = 64)
    private String learnerId;

    @Column(length = 128)
    private String topic;

    @Column(length = 64)
    private String competency;

    @Column(length = 32)
    private String difficulty;

    private Integer totalQuestions;

    private Double score;

    private Double accuracyPercent;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String questionsJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String feedbackJson;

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
