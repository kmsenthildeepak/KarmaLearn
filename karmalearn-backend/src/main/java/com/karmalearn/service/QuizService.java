package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.competency.CompetencyUpdateAiRequest;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.dto.document.CompetencyMappingDto;
import com.karmalearn.dto.quiz.*;
import com.karmalearn.entity.DocumentRecord;
import com.karmalearn.entity.QuizSession;
import com.karmalearn.exception.ForbiddenException;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.DocumentRecordRepository;
import com.karmalearn.repository.LearnerRepository;
import com.karmalearn.repository.QuizSessionRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

@Service
public class QuizService {

    private static final Logger logger = LoggerFactory.getLogger(QuizService.class);
    private static final Set<String> VALID_DIFFICULTIES = Set.of("easy", "medium", "hard", "mixed");

    private final KarmaLearnAiClient aiClient;
    private final QuizSessionRepository quizSessionRepository;
    private final DocumentRecordRepository documentRecordRepository;
    private final LearnerRepository learnerRepository;
    private final ObjectMapper objectMapper;
    private final LearnerService learnerService;
    private final CompetencyService competencyService;

    public QuizService(
            KarmaLearnAiClient aiClient,
            QuizSessionRepository quizSessionRepository,
            DocumentRecordRepository documentRecordRepository,
            LearnerRepository learnerRepository,
            ObjectMapper objectMapper,
            LearnerService learnerService,
            CompetencyService competencyService) {
        this.aiClient = aiClient;
        this.quizSessionRepository = quizSessionRepository;
        this.documentRecordRepository = documentRecordRepository;
        this.learnerRepository = learnerRepository;
        this.objectMapper = objectMapper;
        this.learnerService = learnerService;
        this.competencyService = competencyService;
    }

    @Transactional
    public QuizGenerateResponse generateQuiz(QuizGenerateAppRequest request) {
        if (request.getLearnerId() == null || request.getLearnerId().isBlank()) {
            throw new IllegalArgumentException("learnerId is required for quiz generation");
        }
        if (request.getTopic() == null || request.getTopic().isBlank()) {
            throw new IllegalArgumentException("topic is required for quiz generation");
        }
        if (request.getCompetency() == null || request.getCompetency().isBlank()) {
            throw new IllegalArgumentException("competency is required for quiz generation");
        }

        String difficulty = request.getDifficulty() != null ? request.getDifficulty().trim().toLowerCase(Locale.ROOT) : "medium";
        if (!VALID_DIFFICULTIES.contains(difficulty)) {
            throw new IllegalArgumentException("Invalid difficulty '" + request.getDifficulty() + "'. Allowed: easy, medium, hard, mixed");
        }

        if (!learnerRepository.existsByLearnerId(request.getLearnerId())) {
            throw new ResourceNotFoundException("Learner not found with ID: " + request.getLearnerId());
        }

        if (request.getDocumentId() == null || request.getDocumentId().isBlank()) {
            throw new IllegalArgumentException("documentId is required for quiz generation");
        }

        // Strict document ownership enforcement: reject missing, unowned, or cross-learner DocumentRecords
        DocumentRecord docRecord = documentRecordRepository.findByDocumentId(request.getDocumentId())
                .orElseThrow(() -> new ResourceNotFoundException("Document record not found with ID: " + request.getDocumentId()));
        if (docRecord.getLearnerId() == null || docRecord.getLearnerId().isBlank()) {
            throw new ForbiddenException("Forbidden: document '" + request.getDocumentId() + "' has no verified learner ownership");
        }
        if (!docRecord.getLearnerId().equalsIgnoreCase(request.getLearnerId())) {
            throw new ForbiddenException("Forbidden: document '" + request.getDocumentId() + "' belongs to another learner");
        }
        validateDocumentQuizConsistency(docRecord, request.getTopic(), request.getCompetency());

        QuizGenerateAiRequest aiRequest = QuizGenerateAiRequest.builder()
                .documentId(request.getDocumentId())
                .learnerId(request.getLearnerId())
                .topic(request.getTopic().trim())
                .competency(request.getCompetency().trim())
                .difficulty(difficulty)
                .questionCount(request.getQuestionCount() != null ? request.getQuestionCount() : 5)
                .excludedQuestions(request.getExcludedQuestions())
                .build();

        QuizGenerateResponse response = aiClient.generateQuiz(aiRequest);

        String questionsJson = "";
        try {
            questionsJson = objectMapper.writeValueAsString(response.getQuestions());
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize quiz questions JSON: {}", e.getMessage());
        }

        QuizSession session = QuizSession.builder()
                .quizId(response.getQuizId())
                .documentId(response.getDocumentId())
                .learnerId(request.getLearnerId())
                .topic(response.getTopic())
                .competency(response.getCompetency())
                .difficulty(difficulty)
                .totalQuestions(response.getTotalQuestions())
                .questionsJson(questionsJson)
                .status("GENERATED")
                .build();

        quizSessionRepository.save(session);

        return response;
    }

    private void validateDocumentQuizConsistency(DocumentRecord docRecord, String requestedTopic, String requestedComp) {
        if (docRecord.getCompetencyMappingsJson() != null && !docRecord.getCompetencyMappingsJson().isBlank()) {
            try {
                List<CompetencyMappingDto> mappings = objectMapper.readValue(
                        docRecord.getCompetencyMappingsJson(),
                        new TypeReference<List<CompetencyMappingDto>>() {}
                );
                if (!mappings.isEmpty()) {
                    boolean compMatch = mappings.stream().anyMatch(
                            m -> m.getCompetency() != null && m.getCompetency().equalsIgnoreCase(requestedComp.trim())
                    );
                    if (!compMatch) {
                        List<String> validComps = mappings.stream().map(CompetencyMappingDto::getCompetency).toList();
                        throw new IllegalArgumentException(
                                "Requested competency '" + requestedComp + "' is inconsistent with analyzed document competencies " + validComps
                        );
                    }
                }
            } catch (JsonProcessingException e) {
                logger.warn("Could not parse competencyMappingsJson for doc {}: {}", docRecord.getDocumentId(), e.getMessage());
            }
        }
        if (docRecord.getTopicsJson() != null && !docRecord.getTopicsJson().isBlank()) {
            try {
                List<String> topics = objectMapper.readValue(
                        docRecord.getTopicsJson(),
                        new TypeReference<List<String>>() {}
                );
                if (!topics.isEmpty()) {
                    String reqTopicLow = requestedTopic.trim().toLowerCase(Locale.ROOT);
                    String reqCompLow = requestedComp.trim().toLowerCase(Locale.ROOT);
                    boolean topicMatch = topics.stream().anyMatch(t -> {
                        String tl = t.toLowerCase(Locale.ROOT);
                        return tl.equals(reqTopicLow) || tl.contains(reqTopicLow) || reqTopicLow.contains(tl);
                    }) || reqTopicLow.equals(reqCompLow);
                    if (!topicMatch) {
                        throw new IllegalArgumentException(
                                "Requested topic '" + requestedTopic + "' does not belong to analyzed document topics " + topics
                        );
                    }
                }
            } catch (JsonProcessingException e) {
                logger.warn("Could not parse topicsJson for doc {}: {}", docRecord.getDocumentId(), e.getMessage());
            }
        }
    }

    @Transactional
    public QuizEvaluateResponse evaluateQuiz(String quizId, QuizEvaluateAppRequest request) {
        QuizSession session = quizSessionRepository.findByQuizId(quizId)
                .orElseThrow(() -> new ResourceNotFoundException("Quiz session not found with ID: " + quizId));

        List<QuizMCQDto> cachedQuestions = null;
        if (session.getQuestionsJson() != null && !session.getQuestionsJson().isBlank()) {
            try {
                cachedQuestions = objectMapper.readValue(session.getQuestionsJson(), new TypeReference<List<QuizMCQDto>>() {});
            } catch (JsonProcessingException e) {
                logger.warn("Failed to deserialize cached quiz questions: {}", e.getMessage());
            }
        }

        if (session.getLearnerId() == null || session.getLearnerId().isBlank()) {
            throw new ForbiddenException("Forbidden: quiz '" + quizId + "' has no verified learner ownership");
        }
        if (request != null && request.getLearnerId() != null && !request.getLearnerId().isBlank()
                && !session.getLearnerId().equalsIgnoreCase(request.getLearnerId())) {
            throw new ForbiddenException("Forbidden: quiz '" + quizId + "' belongs to another learner");
        }

        String learnerId = (request != null && request.getLearnerId() != null && !request.getLearnerId().isBlank())
                ? request.getLearnerId()
                : session.getLearnerId();

        if (learnerId == null || learnerId.isBlank()) {
            throw new IllegalArgumentException("learnerId is required to evaluate quiz " + quizId);
        }

        String competency = session.getCompetency();
        if ((competency == null || competency.isBlank()) && cachedQuestions != null && !cachedQuestions.isEmpty()) {
            competency = cachedQuestions.get(0).getCompetency();
        }
        if (competency == null || competency.isBlank()) {
            throw new IllegalArgumentException("Competency metadata missing for quiz session: " + quizId);
        }

        Double previousScore = 0.0;
        try {
            Map<String, Double> compMap = learnerService.getLearnerCompetencyMap(learnerId);
            if (compMap != null && compMap.containsKey(competency) && compMap.get(competency) != null) {
                previousScore = compMap.get(competency);
            }
        } catch (Exception ex) {
            logger.warn("Could not retrieve current competency score for learner '{}', competency '{}': {}",
                    learnerId, competency, ex.getMessage());
        }

        QuizEvaluateAiRequest aiRequest = QuizEvaluateAiRequest.builder()
                .quizId(quizId)
                .learnerId(learnerId)
                .previousScore(previousScore)
                .answers(request != null ? request.getAnswers() : Map.of())
                .questions(cachedQuestions)
                .build();

        QuizEvaluateResponse evalResponse = aiClient.evaluateQuiz(aiRequest);

        // Ensure competency_update is present and persisted
        if (evalResponse.getCompetencyUpdate() == null) {
            try {
                CompetencyUpdateAiRequest compReq = CompetencyUpdateAiRequest.builder()
                        .learnerId(learnerId)
                        .competency(competency)
                        .previousScore(previousScore)
                        .quizAccuracy(evalResponse.getAccuracyPercent())
                        .questionDifficulty(session.getDifficulty() != null ? session.getDifficulty() : "medium")
                        .topicCoverage(1.0)
                        .questionCount(evalResponse.getTotalQuestions() != null ? evalResponse.getTotalQuestions() : 5)
                        .learningActivity("Completed Grounded Quiz: " + quizId)
                        .build();
                CompetencyUpdateResponse compUpdate = competencyService.updateCompetency(compReq);
                evalResponse.setCompetencyUpdate(compUpdate);
            } catch (Exception ex) {
                logger.warn("Fallback competency update failed: {}", ex.getMessage());
            }
        } else {
            try {
                CompetencyUpdateResponse compUpdate = evalResponse.getCompetencyUpdate();
                if (compUpdate.getNewScore() != null) {
                    String targetComp = compUpdate.getCompetency() != null ? compUpdate.getCompetency() : competency;
                    learnerService.updateLearnerCompetency(learnerId, targetComp, compUpdate.getNewScore(), "QUIZ_EVALUATION");
                    logger.info("Persisted updated competency '{}' for learner '{}': {} -> {}",
                            targetComp, learnerId, compUpdate.getPreviousScore(), compUpdate.getNewScore());
                }
            } catch (Exception ex) {
                logger.warn("Failed to persist competency update from AI evaluation: {}", ex.getMessage());
            }
        }

        session.setStatus("EVALUATED");
        session.setScore(evalResponse.getScore());
        session.setAccuracyPercent(evalResponse.getAccuracyPercent());
        session.setEvaluatedAt(LocalDateTime.now());

        try {
            session.setFeedbackJson(objectMapper.writeValueAsString(evalResponse.getFeedback()));
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize quiz feedback JSON: {}", e.getMessage());
        }

        quizSessionRepository.save(session);

        return evalResponse;
    }

    @Transactional(readOnly = true)
    public QuizSession getQuizSession(String quizId) {
        return quizSessionRepository.findByQuizId(quizId)
                .orElseThrow(() -> new ResourceNotFoundException("Quiz session not found with ID: " + quizId));
    }
}
