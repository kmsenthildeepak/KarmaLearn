package com.karmalearn.repository;

import com.karmalearn.entity.CompetencyProfile;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface CompetencyProfileRepository extends JpaRepository<CompetencyProfile, Long> {
    List<CompetencyProfile> findByLearnerId(String learnerId);
    List<CompetencyProfile> findAllByLearnerIdAndCompetency(String learnerId, String competency);
    Optional<CompetencyProfile> findByLearnerIdAndCompetency(String learnerId, String competency);
    void deleteByLearnerId(String learnerId);
}
