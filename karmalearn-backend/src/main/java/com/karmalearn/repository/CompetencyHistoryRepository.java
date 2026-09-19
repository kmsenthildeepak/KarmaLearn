package com.karmalearn.repository;

import com.karmalearn.entity.CompetencyHistory;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface CompetencyHistoryRepository extends JpaRepository<CompetencyHistory, Long> {
    List<CompetencyHistory> findByLearnerIdOrderByTimestampDesc(String learnerId);
    List<CompetencyHistory> findByLearnerIdAndCompetencyOrderByTimestampDesc(String learnerId, String competency);
}
