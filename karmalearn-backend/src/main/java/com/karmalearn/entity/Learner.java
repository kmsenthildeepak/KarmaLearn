package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "learners", indexes = {
    @Index(name = "idx_learner_id", columnList = "learnerId", unique = true)
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Learner {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 64)
    private String learnerId;

    @Column(nullable = false, length = 128)
    private String name;

    @Column(nullable = false, length = 128)
    private String designation;

    @Column(nullable = false, length = 128)
    private String department;

    @Column(nullable = false)
    private Integer experienceYears;

    @Column(length = 128)
    private String role;

    @Column(unique = true, length = 128)
    private String username;

    @Column(length = 256)
    private String passwordHash;

    @Builder.Default
    @Column(nullable = false)
    private Boolean profileCompleted = false;

    @Builder.Default
    @Column(nullable = false)
    private Boolean assessmentCompleted = false;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    private LocalDateTime updatedAt;

    @PrePersist
    protected void onCreate() {
        this.createdAt = LocalDateTime.now();
        this.updatedAt = LocalDateTime.now();
    }

    @PreUpdate
    protected void onUpdate() {
        this.updatedAt = LocalDateTime.now();
    }
}
