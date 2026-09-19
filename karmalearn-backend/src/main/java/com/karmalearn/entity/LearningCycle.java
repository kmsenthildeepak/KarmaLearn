package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "learning_cycles", indexes = {
    @Index(name = "idx_cycle_id", columnList = "cycleId", unique = true),
    @Index(name = "idx_cycle_learner", columnList = "learnerId")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearningCycle {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 64)
    private String cycleId;

    @Column(nullable = false, length = 64)
    private String learnerId;

    @Column(nullable = false, length = 32)
    private String cycleStatus; // completed, failed, partial

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String initialCompetenciesJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String updatedCompetenciesJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String initialRecommendationsJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String finalRecommendationsJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String cycleSummary;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String stageRecordsJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String timingsJson;

    @Column(nullable = false, updatable = false)
    private LocalDateTime startedAt;

    private LocalDateTime completedAt;

    @PrePersist
    protected void onCreate() {
        this.startedAt = LocalDateTime.now();
        if (this.cycleStatus == null) {
            this.cycleStatus = "completed";
        }
    }
}
