package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.auth.LoginRequest;
import com.karmalearn.dto.auth.LoginResponse;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class AuthControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    @Test
    void testValidLoginForNewDemoUser() throws Exception {
        LoginRequest request = LoginRequest.builder()
                .username("kmsenthildeepak@gmail.com")
                .password("Demo@123")
                .build();

        MvcResult result = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.authenticated").value(true))
                .andExpect(jsonPath("$.learnerId").value("LEARNER-DEEPAK-001"))
                .andExpect(jsonPath("$.name").value("Deepak S"))
                .andExpect(jsonPath("$.username").value("kmsenthildeepak@gmail.com"))
                .andExpect(jsonPath("$.profileCompleted").value(false))
                .andExpect(jsonPath("$.assessmentCompleted").value(false))
                .andExpect(jsonPath("$.token").isString())
                .andReturn();

        String responseBody = result.getResponse().getContentAsString();
        // Critical security assertion: password and passwordHash must NEVER be returned in response
        assertFalse(responseBody.contains("passwordHash"));
        assertFalse(responseBody.contains("Demo@123"));
    }

    @Test
    void testValidLoginForCompletedArun() throws Exception {
        LoginRequest request = LoginRequest.builder()
                .username("arun@gmail.com")
                .password("Demo@123")
                .build();

        mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.authenticated").value(true))
                .andExpect(jsonPath("$.learnerId").value("LEARNER-ARUN-001"))
                .andExpect(jsonPath("$.profileCompleted").value(true))
                .andExpect(jsonPath("$.assessmentCompleted").value(true));
    }

    @Test
    void testInvalidPasswordReturns401() throws Exception {
        LoginRequest request = LoginRequest.builder()
                .username("kmsenthildeepak@gmail.com")
                .password("WrongPassword123")
                .build();

        mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401))
                .andExpect(jsonPath("$.message").value("Invalid username or password"));
    }

    @Test
    void testUnknownUsernameReturns401() throws Exception {
        LoginRequest request = LoginRequest.builder()
                .username("nonexistent@domain.gov.in")
                .password("Demo@123")
                .build();

        mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401))
                .andExpect(jsonPath("$.message").value("Invalid username or password"));
    }

    @Test
    void testMeEndpointWithValidToken() throws Exception {
        // First login
        LoginRequest loginReq = LoginRequest.builder()
                .username("elakkian@gmail.com")
                .password("Demo@123")
                .build();

        MvcResult loginResult = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(loginReq)))
                .andExpect(status().isOk())
                .andReturn();

        LoginResponse loginResp = objectMapper.readValue(loginResult.getResponse().getContentAsString(), LoginResponse.class);

        // Fetch /me
        mockMvc.perform(get("/api/auth/me")
                        .header("Authorization", "Bearer " + loginResp.getToken()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.learnerId").value("LEARNER-ELAKKIAN-001"))
                .andExpect(jsonPath("$.username").value("elakkian@gmail.com"));

        // Logout
        mockMvc.perform(post("/api/auth/logout")
                        .header("Authorization", "Bearer " + loginResp.getToken()))
                .andExpect(status().isOk());

        // Fetch /me after logout -> should be 401
        mockMvc.perform(get("/api/auth/me")
                        .header("Authorization", "Bearer " + loginResp.getToken()))
                .andExpect(status().isUnauthorized());
    }
}
