package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "assessment_questions", indexes = {
    @Index(name = "idx_asm_q_id", columnList = "assessmentId, questionId", unique = true)
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentQuestion {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 64)
    private String assessmentId;

    @Column(nullable = false, length = 64)
    private String questionId;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String questionText;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String optionsJson;

    @Column(nullable = false)
    private Integer correctOption;

    @Column(nullable = false, length = 64)
    private String competency;

    @Column(nullable = false, length = 32)
    private String difficulty;
}
