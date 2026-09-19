package com.karmalearn.repository;

import com.karmalearn.entity.LearningCycle;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface LearningCycleRepository extends JpaRepository<LearningCycle, Long> {
    Optional<LearningCycle> findByCycleId(String cycleId);
    List<LearningCycle> findByLearnerIdOrderByStartedAtDesc(String learnerId);
}
