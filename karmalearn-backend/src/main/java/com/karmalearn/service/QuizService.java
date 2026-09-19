package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.competency.CompetencyUpdateAiRequest;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.dto.quiz.*;
import com.karmalearn.entity.QuizSession;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.QuizSessionRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

@Service
public class QuizService {

    private static final Logger logger = LoggerFactory.getLogger(QuizService.class);

    private final KarmaLearnAiClient aiClient;
    private final QuizSessionRepository quizSessionRepository;
    private final ObjectMapper objectMapper;
    private final LearnerService learnerService;
    private final CompetencyService competencyService;

    public QuizService(
            KarmaLearnAiClient aiClient,
            QuizSessionRepository quizSessionRepository,
            ObjectMapper objectMapper,
            LearnerService learnerService,
            CompetencyService competencyService) {
        this.aiClient = aiClient;
        this.quizSessionRepository = quizSessionRepository;
        this.objectMapper = objectMapper;
        this.learnerService = learnerService;
        this.competencyService = competencyService;
    }

    @Transactional
    public QuizGenerateResponse generateQuiz(QuizGenerateAppRequest request) {
        QuizGenerateAiRequest aiRequest = QuizGenerateAiRequest.builder()
                .documentId(request.getDocumentId())
                .learnerId(request.getLearnerId())
                .topic(request.getTopic())
                .competency(request.getCompetency())
                .difficulty(request.getDifficulty())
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
                .difficulty(request.getDifficulty())
                .totalQuestions(response.getTotalQuestions())
                .questionsJson(questionsJson)
                .status("GENERATED")
                .build();

        quizSessionRepository.save(session);

        return response;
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

        String learnerId = (request != null && request.getLearnerId() != null && !request.getLearnerId().isBlank())
                ? request.getLearnerId()
                : (session.getLearnerId() != null && !session.getLearnerId().isBlank() ? session.getLearnerId() : "LEARNER-ARUN-001");

        String competency = session.getCompetency();
        if (competency == null || competency.isBlank()) {
            competency = "Data Visualization";
        }

        Double previousScore = 45.0;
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
