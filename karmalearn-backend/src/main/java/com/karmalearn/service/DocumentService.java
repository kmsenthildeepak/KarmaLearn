package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.document.DocumentAnalysisResponse;
import com.karmalearn.entity.DocumentRecord;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.DocumentRecordRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

@Service
public class DocumentService {

    private static final Logger logger = LoggerFactory.getLogger(DocumentService.class);

    private final KarmaLearnAiClient aiClient;
    private final DocumentRecordRepository documentRecordRepository;
    private final ObjectMapper objectMapper;

    public DocumentService(KarmaLearnAiClient aiClient, DocumentRecordRepository documentRecordRepository, ObjectMapper objectMapper) {
        this.aiClient = aiClient;
        this.documentRecordRepository = documentRecordRepository;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public DocumentAnalysisResponse analyzeDocument(MultipartFile file, String learnerId) {
        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Uploaded file cannot be null or empty");
        }

        DocumentAnalysisResponse response = aiClient.analyzeDocument(file);

        String topicsJson = "";
        String mappingsJson = "";
        try {
            topicsJson = objectMapper.writeValueAsString(response.getTopicsDetected());
            mappingsJson = objectMapper.writeValueAsString(response.getCompetencyMappings());
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize document metadata JSON: {}", e.getMessage());
        }

        final String finalTopicsJson = topicsJson;
        final String finalMappingsJson = mappingsJson;

        DocumentRecord record = documentRecordRepository.findByDocumentId(response.getDocumentId())
                .map(existing -> {
                    existing.setLearnerId(learnerId);
                    existing.setFilename(response.getFilename() != null ? response.getFilename() : file.getOriginalFilename());
                    existing.setFileType(response.getFileType());
                    existing.setFileSizeBytes(file.getSize());
                    existing.setPageOrSlideCount(response.getPageOrSlideCount());
                    existing.setTotalChunks(response.getTotalChunks());
                    existing.setTopicsJson(finalTopicsJson);
                    existing.setCompetencyMappingsJson(finalMappingsJson);
                    return existing;
                })
                .orElseGet(() -> DocumentRecord.builder()
                        .learnerId(learnerId)
                        .documentId(response.getDocumentId())
                        .filename(response.getFilename() != null ? response.getFilename() : file.getOriginalFilename())
                        .fileType(response.getFileType())
                        .fileSizeBytes(file.getSize())
                        .pageOrSlideCount(response.getPageOrSlideCount())
                        .totalChunks(response.getTotalChunks())
                        .topicsJson(finalTopicsJson)
                        .competencyMappingsJson(finalMappingsJson)
                        .build());

        documentRecordRepository.save(record);

        return response;
    }

    @Transactional(readOnly = true)
    public DocumentRecord getDocumentRecord(String documentId) {
        return documentRecordRepository.findByDocumentId(documentId)
                .orElseThrow(() -> new ResourceNotFoundException("Document record not found for ID: " + documentId));
    }
}
