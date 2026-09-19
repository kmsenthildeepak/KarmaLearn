package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "learning_recommendations", indexes = {
    @Index(name = "idx_rec_learner", columnList = "learnerId")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearningRecommendation {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 64)
    private String learnerId;

    private Double totalRecommendedHours;

    @Column(length = 128)
    private String role;

    @Column(length = 128)
    private String department;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String recommendationsJson;

    @Column(nullable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        this.createdAt = LocalDateTime.now();
    }
}
