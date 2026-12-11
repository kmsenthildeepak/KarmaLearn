package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.dto.quiz.*;
import com.karmalearn.entity.QuizSession;
import com.karmalearn.repository.QuizSessionRepository;
import com.karmalearn.service.AuthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class QuizControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private QuizSessionRepository quizSessionRepository;

    @Autowired
    private AuthService authService;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    private String arunToken() {
        return "Bearer " + authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
    }

    @Test
    void testGenerateQuizSuccess() throws Exception {
        ensureArunDoc("DOC-001");
        QuizMCQDto q1 = QuizMCQDto.builder()
                .questionId("QUIZ-001-Q01")
                .question("Which chart type is best for displaying proportions?")
                .options(List.of("Pie Chart", "Line Chart", "Histogram", "Scatter Plot"))
                .correctOption(0)
                .competency("Data Visualization")
                .topic("Charts")
                .difficulty("easy")
                .explanation("Pie charts show proportions")
                .sourceChunkIds(List.of("CHUNK-01"))
                .pageOrSlide(2)
                .build();

        QuizGenerateResponse mockResponse = QuizGenerateResponse.builder()
                .quizId("QUIZ-TEST-001")
                .documentId("DOC-001")
                .competency("Data Visualization")
                .topic("Charts")
                .totalQuestions(1)
                .questions(List.of(q1))
                .build();

        when(aiClient.generateQuiz(any())).thenReturn(mockResponse);

        QuizGenerateAppRequest request = QuizGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic("Charts")
                .competency("Data Visualization")
                .difficulty("easy")
                .questionCount(1)
                .build();

        mockMvc.perform(post("/api/quizzes/generate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.quiz_id").value("QUIZ-TEST-001"))
                .andExpect(jsonPath("$.total_questions").value(1));
    }

    @Test
    void testGenerateQuizWithExcludedQuestionsForwardsToAiClient() throws Exception {
        ensureArunDoc("DOC-001");
        QuizMCQDto q2 = QuizMCQDto.builder()
                .questionId("QUIZ-002-Q01")
                .question("What is a histogram best used to display?")
                .options(List.of("Proportions", "Frequency distribution of a continuous variable", "Ranks", "Totals"))
                .correctOption(1)
                .competency("Data Visualization")
                .topic("Histograms")
                .difficulty("medium")
                .explanation("Histograms show continuous frequency distributions")
                .sourceChunkIds(List.of("CHUNK-02"))
                .pageOrSlide(3)
                .build();

        QuizGenerateResponse mockResponse = QuizGenerateResponse.builder()
                .quizId("QUIZ-REGEN-002")
                .documentId("DOC-001")
                .competency("Data Visualization")
                .topic("Histograms")
                .totalQuestions(1)
                .questions(List.of(q2))
                .build();

        org.mockito.ArgumentCaptor<QuizGenerateAiRequest> captor = org.mockito.ArgumentCaptor.forClass(QuizGenerateAiRequest.class);
        when(aiClient.generateQuiz(captor.capture())).thenReturn(mockResponse);

        List<String> excluded = List.of("Which chart type is best for displaying proportions?");
        QuizGenerateAppRequest request = QuizGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic("Histograms")
                .competency("Data Visualization")
                .difficulty("medium")
                .questionCount(1)
                .excludedQuestions(excluded)
                .build();

        mockMvc.perform(post("/api/quizzes/generate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.quiz_id").value("QUIZ-REGEN-002"));

        QuizGenerateAiRequest captured = captor.getValue();
        org.junit.jupiter.api.Assertions.assertEquals("LEARNER-ARUN-001", captured.getLearnerId());
        org.junit.jupiter.api.Assertions.assertEquals(excluded, captured.getExcludedQuestions());
    }

    @Test
    void testEvaluateQuizSuccess() throws Exception {
        QuizSession session = QuizSession.builder()
                .quizId("QUIZ-EVAL-001")
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic("Charts")
                .competency("Data Visualization")
                .difficulty("easy")
                .totalQuestions(1)
                .status("GENERATED")
                .build();
        quizSessionRepository.save(session);

        AIFeedbackDto feedback = AIFeedbackDto.builder()
                .strengths(List.of("Understands chart types"))
                .weaknesses(List.of())
                .topicsNeedingPractice(List.of())
                .suggestedNextStep("Proceed to multivariate visualization")
                .summary("Excellent performance")
                .build();

        CompetencyUpdateResponse mockCompUpdate = CompetencyUpdateResponse.builder()
                .competency("Data Visualization")
                .previousScore(45.0)
                .learningGain(22.0)
                .newScore(67.0)
                .modelName("mock_evidence_based")
                .explanation("Gained 22.0 points")
                .build();

        QuizEvaluateResponse mockResponse = QuizEvaluateResponse.builder()
                .quizId("QUIZ-EVAL-001")
                .totalQuestions(1)
                .correctCount(1)
                .incorrectCount(0)
                .score(1.0)
                .accuracyPercent(100.0)
                .competencyScores(Map.of("Data Visualization", 100.0))
                .competencyUpdate(mockCompUpdate)
                .feedback(feedback)
                .build();

        when(aiClient.evaluateQuiz(any())).thenReturn(mockResponse);

        QuizEvaluateAppRequest request = QuizEvaluateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .answers(Map.of("QUIZ-001-Q01", 0))
                .build();

        mockMvc.perform(post("/api/quizzes/QUIZ-EVAL-001/evaluate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.quiz_id").value("QUIZ-EVAL-001"))
                .andExpect(jsonPath("$.accuracy_percent").value(100.0))
                .andExpect(jsonPath("$.feedback.summary").value("Excellent performance"))
                .andExpect(jsonPath("$.competency_update.learning_gain").value(22.0))
                .andExpect(jsonPath("$.competency_update.new_score").value(67.0));
    }

    @Test
    void testEvaluateQuizNotFound() throws Exception {
        QuizEvaluateAppRequest request = QuizEvaluateAppRequest.builder()
                .answers(Map.of("Q1", 0))
                .build();

        mockMvc.perform(post("/api/quizzes/NONEXISTENT-QUIZ/evaluate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }

    @Test
    void testGetQuizSessionSuccess() throws Exception {
        QuizSession session = QuizSession.builder()
                .quizId("QUIZ-GET-001")
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic("Charts")
                .competency("Data Visualization")
                .status("GENERATED")
                .totalQuestions(5)
                .build();
        quizSessionRepository.save(session);

        mockMvc.perform(get("/api/quizzes/QUIZ-GET-001")
                        .header("Authorization", arunToken()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.quizId").value("QUIZ-GET-001"))
                .andExpect(jsonPath("$.status").value("GENERATED"));
    }

    @Test
    void testGetQuizSessionNotFound() throws Exception {
        mockMvc.perform(get("/api/quizzes/QUIZ-UNKNOWN")
                        .header("Authorization", arunToken()))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }

    @Autowired
    private com.karmalearn.repository.DocumentRecordRepository documentRecordRepository;

    private void ensureArunDoc(String documentId) {
        if (documentRecordRepository.findByDocumentId(documentId).isEmpty()) {
            documentRecordRepository.save(com.karmalearn.entity.DocumentRecord.builder()
                    .learnerId("LEARNER-ARUN-001")
                    .documentId(documentId)
                    .filename("test_charts.pdf")
                    .fileType("pdf")
                    .topicsJson("[\"Charts\",\"Histograms\"]")
                    .competencyMappingsJson("[{\"competency\":\"Data Visualization\",\"confidence\":0.9}]")
                    .build());
        }
    }

    @Test
    void testGenerateQuizRejectsBlankCompetencyAndTopic() throws Exception {
        QuizGenerateAppRequest request = QuizGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic(" ")
                .competency("")
                .difficulty("medium")
                .questionCount(5)
                .build();

        mockMvc.perform(post("/api/quizzes/generate")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isBadRequest());
    }

    @Test
    void testGenerateQuizRejectsMismatchedDocumentCompetency() throws Exception {
        com.karmalearn.entity.DocumentRecord doc = com.karmalearn.entity.DocumentRecord.builder()
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-NET-MISMATCH")
                .filename("UnitV_Application_Layer.docx")
                .fileType("docx")
                .topicsJson("[\"Application Layer Protocols\"]")
                .competencyMappingsJson("[{\"competency\":\"Computer Networks\",\"confidence\":0.75}]")
                .build();
        documentRecordRepository.save(doc);

        QuizGenerateAppRequest request = QuizGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-NET-MISMATCH")
                .topic("Application Layer Protocols")
                .competency("Data Visualization")
                .difficulty("medium")
                .questionCount(5)
                .build();

        mockMvc.perform(post("/api/quizzes/generate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value(org.hamcrest.Matchers.containsString("Computer Networks")));
    }

    @Test
    void testGenerateQuizRejectsCrossLearnerAccessWhenAuthenticated() throws Exception {
        String loginBody = "{\"username\":\"elakkian@gmail.com\",\"password\":\"Demo@123\"}";
        String loginResp = mockMvc.perform(post("/api/auth/login")
                .contentType(MediaType.APPLICATION_JSON)
                .content(loginBody))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        String token = objectMapper.readTree(loginResp).get("token").asText();

        QuizGenerateAppRequest request = QuizGenerateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic("Charts")
                .competency("Data Visualization")
                .difficulty("medium")
                .questionCount(5)
                .build();

        mockMvc.perform(post("/api/quizzes/generate")
                .header("Authorization", "Bearer " + token)
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isForbidden());
    }

    @Test
    void testEvaluateQuizFailsWhenSessionCompetencyBlank() throws Exception {
        QuizSession session = QuizSession.builder()
                .quizId("QUIZ-NO-COMP")
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-001")
                .topic("Charts")
                .competency(" ")
                .difficulty("medium")
                .totalQuestions(1)
                .status("GENERATED")
                .build();
        quizSessionRepository.save(session);

        QuizEvaluateAppRequest request = QuizEvaluateAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .answers(Map.of("Q1", 0))
                .build();

        mockMvc.perform(post("/api/quizzes/QUIZ-NO-COMP/evaluate")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isBadRequest());
    }
}