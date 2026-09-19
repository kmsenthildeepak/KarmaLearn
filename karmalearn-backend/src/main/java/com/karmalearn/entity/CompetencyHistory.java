package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "competency_history", indexes = {
    @Index(name = "idx_ch_learner", columnList = "learnerId"),
    @Index(name = "idx_ch_comp", columnList = "competency")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyHistory {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 64)
    private String learnerId;

    @Column(nullable = false, length = 64)
    private String competency;

    @Column(nullable = false)
    private Double previousScore;

    @Column(nullable = false)
    private Double newScore;

    @Column(nullable = false, length = 64)
    private String source;

    @Column(nullable = false)
    private LocalDateTime timestamp;

    @PrePersist
    protected void onCreate() {
        if (this.timestamp == null) {
            this.timestamp = LocalDateTime.now();
        }
    }
}
