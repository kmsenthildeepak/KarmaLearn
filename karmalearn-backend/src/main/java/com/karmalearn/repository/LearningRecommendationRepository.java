package com.karmalearn.repository;

import com.karmalearn.entity.LearningRecommendation;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface LearningRecommendationRepository extends JpaRepository<LearningRecommendation, Long> {
    List<LearningRecommendation> findByLearnerIdOrderByCreatedAtDesc(String learnerId);
}
