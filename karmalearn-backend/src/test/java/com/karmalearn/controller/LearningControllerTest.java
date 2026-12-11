package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.learning.*;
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
class LearningControllerTest {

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
    void testRecommendLearningSuccess() throws Exception {
        RankedResourceDto res1 = RankedResourceDto.builder()
                .id("IGOT-DV-001")
                .source("IGOT")
                .title("Official Statistics Data Visualization")
                .competencies(List.of("Data Visualization"))
                .durationHours(6.0)
                .level("Intermediate")
                .recommendationScore(92.5)
                .matchedCompetency("Data Visualization")
                .priority("HIGH")
                .reason("Directly targets high priority gap")
                .build();

        CompetencyLearningPathDto path1 = CompetencyLearningPathDto.builder()
                .competency("Data Visualization")
                .priority("HIGH")
                .estimatedLearningTimeHours(6.0)
                .modulesSummary(List.of("Intro to Charts", "Dashboarding"))
                .resources(List.of(res1))
                .build();

        LearningRecommendResponse mockResponse = LearningRecommendResponse.builder()
                .role("Statistical Officer")
                .department("Official Statistics")
                .disclaimer("Demo recommendations")
                .totalRecommendedHours(6.0)
                .learningPaths(List.of(path1))
                .allRankedResources(List.of(res1))
                .build();

        when(aiClient.recommendLearning(any())).thenReturn(mockResponse);

        LearningRecommendAppRequest request = LearningRecommendAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .gaps(Map.of("Data Visualization", 35.0))
                .build();

        mockMvc.perform(post("/api/learning/recommend")
                .header("Authorization", tokenFor("LEARNER-ARUN-001", "LEARNER"))
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("Statistical Officer"))
                .andExpect(jsonPath("$.total_recommended_hours").value(6.0))
                .andExpect(jsonPath("$.learning_paths[0].competency").value("Data Visualization"))
                .andExpect(jsonPath("$.all_ranked_resources[0].id").value("IGOT-DV-001"));
    }

    @Test
    void testRecommendLearningMissingLearner() throws Exception {
        LearningRecommendAppRequest request = LearningRecommendAppRequest.builder()
                .learnerId("LEARNER-DOES-NOT-EXIST")
                .build();

        mockMvc.perform(post("/api/learning/recommend")
                .header("Authorization", tokenFor("ADMIN-001", "ADMIN"))
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }
}