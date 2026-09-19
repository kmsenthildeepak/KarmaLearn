package com.karmalearn.repository;

import com.karmalearn.entity.Learner;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface LearnerRepository extends JpaRepository<Learner, Long> {
    Optional<Learner> findByLearnerId(String learnerId);
    boolean existsByLearnerId(String learnerId);
    Optional<Learner> findByUsername(String username);
    boolean existsByUsername(String username);
}
