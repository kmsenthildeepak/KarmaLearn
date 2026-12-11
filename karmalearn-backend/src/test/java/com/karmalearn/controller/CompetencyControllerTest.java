package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.competency.*;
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
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class CompetencyControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private AuthService authService;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    private String tokenFor(String learnerId, String role) {
        return "Bearer " + authService.generateJwtToken(learnerId, learnerId + "@test.gov.in", role, 3600);
    }

    @Test
    void testAnalyzeCompetenciesSuccess() throws Exception {
        CompetencyGapItemDto gap1 = CompetencyGapItemDto.builder()
                .competency("Data Visualization")
                .currentScore(45.0)
                .requiredScore(80.0)
                .gap(35.0)
                .priority("HIGH")
                .roleImportance(1.0)
                .build();

        CompetencyAnalyzeResponse mockAiResponse = CompetencyAnalyzeResponse.builder()
                .role("Statistical Officer")
                .isDemoThreshold(true)
                .disclaimer("Demo thresholds")
                .gaps(List.of(gap1))
                .prioritySummary(Map.of("HIGH", List.of("Data Visualization")))
                .aiSummary("Target high priority gaps")
                .build();

        when(aiClient.analyzeCompetencies(any())).thenReturn(mockAiResponse);

        CompetencyAnalyzeAppRequest request = CompetencyAnalyzeAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .build();

        mockMvc.perform(post("/api/competencies/analyze")
                .header("Authorization", tokenFor("LEARNER-ARUN-001", "LEARNER"))
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("Statistical Officer"))
                .andExpect(jsonPath("$.gaps[0].competency").value("Data Visualization"))
                .andExpect(jsonPath("$.gaps[0].gap").value(35.0))
                .andExpect(jsonPath("$.gaps[0].priority").value("HIGH"));
    }

    @Test
    void testAnalyzeCompetenciesDataScientistExplicitScores() throws Exception {
        Map<String, Double> scores = Map.of(
                "Python", 75.0,
                "Data Management", 50.0,
                "Data Visualization", 0.0,
                "Statistical Analysis", 50.0
        );

        CompetencyAnalyzeResponse mockAiResponse = CompetencyAnalyzeResponse.builder()
                .role("Data Scientist / Technical Officer")
                .isDemoThreshold(true)
                .disclaimer("Demo thresholds")
                .gaps(List.of(
                        CompetencyGapItemDto.builder().competency("Data Visualization").currentScore(0.0).requiredScore(80.0).gap(80.0).priority("HIGH").build(),
                        CompetencyGapItemDto.builder().competency("Data Management").currentScore(50.0).requiredScore(80.0).gap(30.0).priority("HIGH").build(),
                        CompetencyGapItemDto.builder().competency("Statistical Analysis").currentScore(50.0).requiredScore(75.0).gap(25.0).priority("HIGH").build(),
                        CompetencyGapItemDto.builder().competency("Python").currentScore(75.0).requiredScore(85.0).gap(10.0).priority("MEDIUM").build()
                ))
                .prioritySummary(Map.of("HIGH", List.of("Data Visualization", "Data Management", "Statistical Analysis"), "MEDIUM", List.of("Python")))
                .aiSummary("The learner exhibits solid performance in Python (75%) and foundational proficiency in Data Management (50%).")
                .build();

        org.mockito.ArgumentCaptor<CompetencyAnalyzeAiRequest> captor = org.mockito.ArgumentCaptor.forClass(CompetencyAnalyzeAiRequest.class);
        when(aiClient.analyzeCompetencies(captor.capture())).thenReturn(mockAiResponse);

        CompetencyAnalyzeAppRequest request = CompetencyAnalyzeAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .role("Data Scientist / Technical Officer")
                .currentScores(scores)
                .build();

        mockMvc.perform(post("/api/competencies/analyze")
                .header("Authorization", tokenFor("LEARNER-ARUN-001", "LEARNER"))
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("Data Scientist / Technical Officer"))
                .andExpect(jsonPath("$.gaps.length()").value(4))
                .andExpect(jsonPath("$.ai_summary").value(org.hamcrest.Matchers.containsString("Python (75%)")));

        CompetencyAnalyzeAiRequest aiReq = captor.getValue();
        org.junit.jupiter.api.Assertions.assertEquals("Data Scientist / Technical Officer", aiReq.getRole());
        org.junit.jupiter.api.Assertions.assertEquals(4, aiReq.getCurrentScores().size());
        org.junit.jupiter.api.Assertions.assertFalse(aiReq.getCurrentScores().containsKey("Communication"));
    }

    @Test
    void testAnalyzeCompetenciesMissingLearner() throws Exception {
        CompetencyAnalyzeAppRequest request = CompetencyAnalyzeAppRequest.builder()
                .learnerId("NON-EXISTENT-LEARNER")
                .build();

        mockMvc.perform(post("/api/competencies/analyze")
                .header("Authorization", tokenFor("ADMIN-001", "ADMIN"))
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }

    @Test
    void testUpdateCompetencySuccess() throws Exception {
        CompetencyUpdateResponse mockResponse = CompetencyUpdateResponse.builder()
                .competency("Data Visualization")
                .previousScore(45.0)
                .learningGain(22.0)
                .newScore(67.0)
                .modelName("MVP model")
                .gainBreakdown(Map.of("accuracy_gain", 18.0, "difficulty_gain", 4.0))
                .explanation("Gained 22 points")
                .build();

        when(aiClient.updateCompetency(any())).thenReturn(mockResponse);

        CompetencyUpdateAiRequest request = CompetencyUpdateAiRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .competency("Data Visualization")
                .previousScore(45.0)
                .quizAccuracy(100.0)
                .questionDifficulty("medium")
                .topicCoverage(1.0)
                .questionCount(5)
                .build();

        mockMvc.perform(post("/api/competencies/update")
                .header("Authorization", tokenFor("LEARNER-ARUN-001", "LEARNER"))
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.competency").value("Data Visualization"))
                .andExpect(jsonPath("$.previous_score").value(45.0))
                .andExpect(jsonPath("$.new_score").value(67.0));
    }
}