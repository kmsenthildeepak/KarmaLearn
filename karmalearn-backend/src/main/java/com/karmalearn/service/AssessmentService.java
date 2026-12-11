package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.assessment.*;
import com.karmalearn.entity.*;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.*;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class AssessmentService {

    private static final Logger logger = LoggerFactory.getLogger(AssessmentService.class);

    private final KarmaLearnAiClient aiClient;
    private final LearnerRepository learnerRepository;
    private final CompetencyProfileRepository competencyProfileRepository;
    private final CompetencyHistoryRepository competencyHistoryRepository;
    private final AssessmentSessionRepository assessmentSessionRepository;
    private final AssessmentQuestionRepository assessmentQuestionRepository;
    private final AssessmentAnswerRepository assessmentAnswerRepository;
    private final LearnerService learnerService;
    private final ObjectMapper objectMapper;

    @Transactional
    public AssessmentResponse generateAssessment(AssessmentGenerateAppRequest request) {
        String learnerId = request.getLearnerId();
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        Map<String, Double> currentCompetencies = learnerService.getLearnerCompetencyMap(learnerId);

        String effectiveRole = learner.getRole() != null && !learner.getRole().isBlank()
                ? learner.getRole()
                : learner.getDesignation();

        AssessmentGenerateAiRequest aiRequest = AssessmentGenerateAiRequest.builder()
                .role(effectiveRole)
                .designation(learner.getDesignation())
                .learnerId(learnerId)
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .currentCompetencies(currentCompetencies)
                .questionCount(request.getQuestionCount() != null ? request.getQuestionCount() : 10)
                .build();

        AssessmentResponse response = aiClient.generateAssessment(aiRequest);

        String blueprintJson = "";
        try {
            blueprintJson = objectMapper.writeValueAsString(response.getBlueprint());
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize blueprint JSON: {}", e.getMessage());
        }

        AssessmentSession session = AssessmentSession.builder()
                .assessmentId(response.getAssessmentId())
                .learnerId(learnerId)
                .role(response.getRole())
                .department(response.getDepartment())
                .totalQuestions(response.getTotalQuestions())
                .blueprintJson(blueprintJson)
                .status("GENERATED")
                .build();

        assessmentSessionRepository.save(session);

        if (response.getQuestions() != null) {
            for (AssessmentQuestionDto qDto : response.getQuestions()) {
                String optionsJson = "";
                try {
                    optionsJson = objectMapper.writeValueAsString(qDto.getOptions());
                } catch (JsonProcessingException e) {
                    logger.warn("Failed to serialize options JSON for question {}: {}", qDto.getQuestionId(), e.getMessage());
                }

                AssessmentQuestion question = AssessmentQuestion.builder()
                        .assessmentId(response.getAssessmentId())
                        .questionId(qDto.getQuestionId())
                        .questionText(qDto.getQuestion())
                        .optionsJson(optionsJson)
                        .correctOption(qDto.getCorrectOption() != null ? qDto.getCorrectOption() : 0)
                        .competency(qDto.getCompetency())
                        .difficulty(qDto.getDifficulty())
                        .build();

                assessmentQuestionRepository.save(question);
            }
        }

        return response;
    }

    @Transactional(readOnly = true)
    public AssessmentSession getAssessmentSession(String assessmentId) {
        return assessmentSessionRepository.findByAssessmentId(assessmentId)
                .orElseThrow(() -> new ResourceNotFoundException("Assessment session not found with ID: " + assessmentId));
    }

    @Transactional(readOnly = true)
    public AssessmentResponse getAssessment(String assessmentId) {
        AssessmentSession session = assessmentSessionRepository.findByAssessmentId(assessmentId)
                .orElseThrow(() -> new ResourceNotFoundException("Assessment session not found with ID: " + assessmentId));

        try {
            return aiClient.getAssessment(assessmentId);
        } catch (com.karmalearn.exception.AiServiceException ex) {
            logger.warn("AI store lookup failed for assessment {} ({}); reconstructing from persisted DB questions.", assessmentId, ex.getMessage());
            List<AssessmentQuestionDto> dbQuestions = loadPersistedQuestionDtos(assessmentId);
            Map<String, Map<String, Integer>> bp = new java.util.HashMap<>();
            if (session.getBlueprintJson() != null && !session.getBlueprintJson().isBlank()) {
                try {
                    bp = objectMapper.readValue(session.getBlueprintJson(), new com.fasterxml.jackson.core.type.TypeReference<Map<String, Map<String, Integer>>>() {});
                } catch (Exception ignored) {
                }
            }
            return AssessmentResponse.builder()
                    .assessmentId(session.getAssessmentId())
                    .role(session.getRole())
                    .department(session.getDepartment())
                    .blueprint(bp)
                    .totalQuestions(session.getTotalQuestions() != null ? session.getTotalQuestions() : dbQuestions.size())
                    .questions(dbQuestions)
                    .build();
        }
    }

    private List<AssessmentQuestionDto> loadPersistedQuestionDtos(String assessmentId) {
        List<AssessmentQuestion> persisted = assessmentQuestionRepository.findByAssessmentId(assessmentId);
        List<AssessmentQuestionDto> dtos = new java.util.ArrayList<>();
        for (AssessmentQuestion pq : persisted) {
            List<String> opts = List.of();
            if (pq.getOptionsJson() != null && !pq.getOptionsJson().isBlank()) {
                try {
                    opts = objectMapper.readValue(pq.getOptionsJson(), new com.fasterxml.jackson.core.type.TypeReference<List<String>>() {});
                } catch (Exception ignored) {
                }
            }
            dtos.add(AssessmentQuestionDto.builder()
                    .questionId(pq.getQuestionId())
                    .question(pq.getQuestionText())
                    .options(opts)
                    .correctOption(pq.getCorrectOption())
                    .competency(pq.getCompetency())
                    .subcompetency(pq.getCompetency())
                    .difficulty(pq.getDifficulty())
                    .weight(1.0)
                    .explanation("Evaluated against stored assessment question.")
                    .build());
        }
        return dtos;
    }

    @Transactional(readOnly = true)
    public List<AssessmentHistoryDto> getLearnerAssessmentHistory(String learnerId) {
        return assessmentSessionRepository.findByLearnerId(learnerId).stream()
                .map(s -> AssessmentHistoryDto.builder()
                        .assessmentId(s.getAssessmentId())
                        .learnerId(s.getLearnerId())
                        .role(s.getRole())
                        .status(s.getStatus())
                        .score(s.getScore())
                        .maxScore(s.getMaxScore())
                        .accuracyPercent(s.getAccuracyPercent())
                        .createdAt(s.getCreatedAt())
                        .evaluatedAt(s.getEvaluatedAt())
                        .build())
                .collect(Collectors.toList());
    }

    @Transactional
    public AssessmentEvaluateResponse evaluateAssessment(String assessmentId, AssessmentEvaluateAppRequest request) {
        AssessmentSession session = assessmentSessionRepository.findByAssessmentId(assessmentId)
                .orElseThrow(() -> new ResourceNotFoundException("Assessment session not found with ID: " + assessmentId));

        if ("EVALUATED".equalsIgnoreCase(session.getStatus())) {
            throw new IllegalArgumentException(
                    "Assessment '" + assessmentId + "' has already been evaluated. Please start a new assessment attempt."
            );
        }

        List<AssessmentQuestionDto> cachedQuestions = loadPersistedQuestionDtos(assessmentId);
        AssessmentEvaluateAiRequest aiRequest = AssessmentEvaluateAiRequest.builder()
                .assessmentId(assessmentId)
                .answers(request.getAnswers())
                .questions(cachedQuestions.isEmpty() ? null : cachedQuestions)
                .build();

        AssessmentEvaluateResponse evalResponse = aiClient.evaluateAssessment(aiRequest);

        // Ensure question text & options are populated on question_results for result breakdown UI
        if (evalResponse.getQuestionResults() != null && !cachedQuestions.isEmpty()) {
            Map<String, AssessmentQuestionDto> qMap = cachedQuestions.stream()
                    .collect(Collectors.toMap(AssessmentQuestionDto::getQuestionId, q -> q, (a, b) -> a));
            for (QuestionResultDto qr : evalResponse.getQuestionResults()) {
                AssessmentQuestionDto pq = qMap.get(qr.getQuestionId());
                if (pq != null) {
                    if (qr.getQuestion() == null || qr.getQuestion().isBlank()) {
                        qr.setQuestion(pq.getQuestion());
                    }
                    if (qr.getOptions() == null || qr.getOptions().isEmpty()) {
                        qr.setOptions(pq.getOptions());
                    }
                }
            }
        }

        session.setStatus("EVALUATED");
        session.setScore(evalResponse.getTotalScore());
        session.setMaxScore(evalResponse.getMaxScore());
        session.setAccuracyPercent(evalResponse.getAccuracyPercent());
        session.setEvaluatedAt(LocalDateTime.now());
        assessmentSessionRepository.save(session);

        if (request.getAnswers() != null) {
            List<QuestionResultDto> results = evalResponse.getQuestionResults();
            for (Map.Entry<String, Integer> entry : request.getAnswers().entrySet()) {
                String qId = entry.getKey();
                Integer selectedOpt = entry.getValue();

                Boolean isCorrect = null;
                Integer correctOpt = null;
                if (results != null) {
                    for (QuestionResultDto r : results) {
                        if (qId.equals(r.getQuestionId())) {
                            isCorrect = r.getIsCorrect();
                            correctOpt = r.getCorrectOption();
                            break;
                        }
                    }
                }

                AssessmentAnswer answer = AssessmentAnswer.builder()
                        .assessmentId(assessmentId)
                        .learnerId(session.getLearnerId())
                        .questionId(qId)
                        .selectedOption(selectedOpt)
                        .correctOption(correctOpt)
                        .isCorrect(isCorrect)
                        .build();

                assessmentAnswerRepository.save(answer);
            }
        }

        // Persist evaluated competency scores to DB using safe deduplicated upsert
        Map<String, Double> competencyScores = evalResponse.getCompetencyScores();
        if (competencyScores != null && !competencyScores.isEmpty()) {
            for (Map.Entry<String, Double> entry : competencyScores.entrySet()) {
                learnerService.updateLearnerCompetency(
                        session.getLearnerId(),
                        entry.getKey(),
                        entry.getValue(),
                        "BASELINE_ASSESSMENT"
                );
            }
        }

        // Mark learner assessment as completed
        learnerRepository.findByLearnerId(session.getLearnerId()).ifPresent(l -> {
            l.setAssessmentCompleted(true);
            learnerRepository.save(l);
        });

        return evalResponse;
    }
}
