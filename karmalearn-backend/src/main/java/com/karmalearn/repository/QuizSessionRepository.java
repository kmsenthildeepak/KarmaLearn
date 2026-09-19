package com.karmalearn.repository;

import com.karmalearn.entity.QuizSession;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface QuizSessionRepository extends JpaRepository<QuizSession, Long> {
    Optional<QuizSession> findByQuizId(String quizId);
    List<QuizSession> findByLearnerIdOrderByCreatedAtDesc(String learnerId);
    List<QuizSession> findByDocumentId(String documentId);
}
