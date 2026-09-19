package com.karmalearn.repository;

import com.karmalearn.entity.AssessmentQuestion;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface AssessmentQuestionRepository extends JpaRepository<AssessmentQuestion, Long> {
    List<AssessmentQuestion> findByAssessmentId(String assessmentId);
    Optional<AssessmentQuestion> findByAssessmentIdAndQuestionId(String assessmentId, String questionId);
}
