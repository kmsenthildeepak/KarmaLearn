package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.assessment.*;
import com.karmalearn.entity.AssessmentSession;
import com.karmalearn.exception.AiServiceException;
import com.karmalearn.repository.AssessmentSessionRepository;
import com.karmalearn.service.AuthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class AssessmentControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private AssessmentSessionRepository assessmentSessionRepository;

    @Autowired
    private AuthService authService;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    private String arunToken() {
        return "Bearer " + authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
    }

    @Test
    void testGenerateAssessmentSuccess() throws Exception {
        AssessmentQuestionDto q1 = AssessmentQuestionDto.builder()
                .questionId("Q-DV-001")
                .question("What is the primary function of a box plot?")
                .options(List.of("Show distribution quartiles", "Show categorical frequency", "Show map topology", "Show text length"))
                .correctOption(0)
                .competency("Data Visualization")
                .difficulty("easy")
                .build();

        AssessmentResponse mockAiResponse = AssessmentResponse.builder()
                .assessmentId("ASM-TEST-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(1)
                .blueprint(Map.of("Data Visualization", Map.of("easy", 1)))
                .questions(List.of(q1))
                .build();

        when(aiClient.generateAssessment(any())).thenReturn(mockAiResponse);

        AssessmentGenerateAppRequest request = AssessmentGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .questionCount(10)
                .build();

        mockMvc.perform(post("/api/assessments/generate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.assessment_id").value("ASM-TEST-001"))
                .andExpect(jsonPath("$.role").value("Statistical Officer"))
                .andExpect(jsonPath("$.total_questions").value(1));
    }

    @Test
    void testGetAssessmentSuccess() throws Exception {
        AssessmentSession session = AssessmentSession.builder()
                .assessmentId("ASM-GET-001")
                .learnerId("LEARNER-ARUN-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(1)
                .status("GENERATED")
                .build();
        assessmentSessionRepository.save(session);

        AssessmentResponse mockResponse = AssessmentResponse.builder()
                .assessmentId("ASM-GET-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(1)
                .build();

        when(aiClient.getAssessment("ASM-GET-001")).thenReturn(mockResponse);

        mockMvc.perform(get("/api/assessments/ASM-GET-001")
                        .header("Authorization", arunToken()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.assessment_id").value("ASM-GET-001"));
    }

    @Test
    void testGetAssessmentNotFound() throws Exception {
        mockMvc.perform(get("/api/assessments/ASM-NON-EXISTENT")
                        .header("Authorization", arunToken()))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }

    @Test
    void testEvaluateAssessmentSuccess() throws Exception {
        AssessmentSession session = AssessmentSession.builder()
                .assessmentId("ASM-EVAL-001")
                .learnerId("LEARNER-ARUN-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(2)
                .status("GENERATED")
                .build();
        assessmentSessionRepository.save(session);

        QuestionResultDto r1 = QuestionResultDto.builder()
                .questionId("Q-DV-001")
                .userAnswer(0)
                .correctOption(0)
                .isCorrect(true)
                .competency("Data Visualization")
                .difficulty("easy")
                .build();

        AssessmentEvaluateResponse mockEvalResponse = AssessmentEvaluateResponse.builder()
                .assessmentId("ASM-EVAL-001")
                .totalQuestions(2)
                .answeredCount(1)
                .correctCount(1)
                .totalScore(1.0)
                .maxScore(2.0)
                .accuracyPercent(50.0)
                .competencyScores(Map.of("Data Visualization", 50.0))
                .difficultyScores(Map.of("easy", 100.0))
                .questionResults(List.of(r1))
                .build();

        when(aiClient.evaluateAssessment(any())).thenReturn(mockEvalResponse);

        AssessmentEvaluateAppRequest request = AssessmentEvaluateAppRequest.builder()
                .answers(Map.of("Q-DV-001", 0))
                .build();

        mockMvc.perform(post("/api/assessments/ASM-EVAL-001/evaluate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.assessment_id").value("ASM-EVAL-001"))
                .andExpect(jsonPath("$.total_score").value(1.0))
                .andExpect(jsonPath("$.accuracy_percent").value(50.0));
    }

    @Autowired
    private com.karmalearn.repository.AssessmentQuestionRepository assessmentQuestionRepository;

    @Test
    void testGenerateAssessmentAiError() throws Exception {
        when(aiClient.generateAssessment(any())).thenThrow(new AiServiceException("KarmaLearn AI service unavailable", 503));

        AssessmentGenerateAppRequest request = AssessmentGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .questionCount(10)
                .build();

        mockMvc.perform(post("/api/assessments/generate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.status").value(503))
                .andExpect(jsonPath("$.message").value("KarmaLearn AI service unavailable"));
    }

    @Test
    void testGetAssessmentReconstructsFromDbWhenAiStoreColdRestarted() throws Exception {
        AssessmentSession session = AssessmentSession.builder()
                .assessmentId("ASM-COLD-001")
                .learnerId("LEARNER-ARUN-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(1)
                .status("GENERATED")
                .build();
        assessmentSessionRepository.save(session);

        assessmentQuestionRepository.save(com.karmalearn.entity.AssessmentQuestion.builder()
                .assessmentId("ASM-COLD-001")
                .questionId("Q-COLD-01")
                .questionText("Which chart starts at a zero baseline?")
                .optionsJson("[\"Bar chart\",\"Scatter plot\",\"Pie chart\",\"Heatmap\"]")
                .correctOption(0)
                .competency("Data Visualization")
                .difficulty("easy")
                .build());

        when(aiClient.getAssessment("ASM-COLD-001"))
                .thenThrow(new AiServiceException("Assessment 'ASM-COLD-001' not found.", 404));

        mockMvc.perform(get("/api/assessments/ASM-COLD-001")
                        .header("Authorization", arunToken()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.assessment_id").value("ASM-COLD-001"))
                .andExpect(jsonPath("$.questions[0].question_id").value("Q-COLD-01"))
                .andExpect(jsonPath("$.questions[0].options[0]").value("Bar chart"));
    }

    @Test
    void testDoubleEvaluateAssessmentRejectedWith400() throws Exception {
        AssessmentSession session = AssessmentSession.builder()
                .assessmentId("ASM-DUP-001")
                .learnerId("LEARNER-ARUN-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(1)
                .status("EVALUATED")
                .build();
        assessmentSessionRepository.save(session);

        AssessmentEvaluateAppRequest request = AssessmentEvaluateAppRequest.builder()
                .answers(Map.of("Q1", 0))
                .build();

        mockMvc.perform(post("/api/assessments/ASM-DUP-001/evaluate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isBadRequest());
    }
}