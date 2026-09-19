package com.karmalearn.repository;

import com.karmalearn.entity.DocumentRecord;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface DocumentRecordRepository extends JpaRepository<DocumentRecord, Long> {
    Optional<DocumentRecord> findByDocumentId(String documentId);
    List<DocumentRecord> findByLearnerIdOrderByUploadedAtDesc(String learnerId);
}
