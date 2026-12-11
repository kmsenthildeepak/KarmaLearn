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

    @Autowired
    private com.karmalearn.service.AuthService authService;

    @Test
    void testRegisterLearnerSuccessAndDuplicateRejectedWith409() throws Exception {
        com.karmalearn.dto.auth.RegisterRequest regReq = com.karmalearn.dto.auth.RegisterRequest.builder()
                .name("Priya Nair")
                .username("priya.nair@mospi.gov.in")
                .password("SecurePass@2026")
                .build();

        mockMvc.perform(post("/api/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(regReq)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.authenticated").value(true))
                .andExpect(jsonPath("$.username").value("priya.nair@mospi.gov.in"))
                .andExpect(jsonPath("$.token").isString());

        // Duplicate registration must return 409 Conflict, never 500
        mockMvc.perform(post("/api/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(regReq)))
                .andExpect(status().isConflict());
    }

    @Test
    void testExpiredJwtRejectedWith401() throws Exception {
        String expiredToken = authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", -10);
        mockMvc.perform(get("/api/auth/me")
                        .header("Authorization", "Bearer " + expiredToken))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.message").value("Session token expired"));
    }

    @Test
    void testAdminRbacEnforcedOnAdminOverview() throws Exception {
        // Learner token must fail admin endpoint with 403 Forbidden
        String learnerJwt = authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
        mockMvc.perform(get("/api/admin/overview")
                        .header("Authorization", "Bearer " + learnerJwt))
                .andExpect(status().isForbidden());

        // Admin login returns JWT allowing /api/admin/overview
        LoginRequest adminReq = LoginRequest.builder()
                .username("admin@karmalearn.gov.in")
                .password("Demo@123")
                .build();
        MvcResult adminLogin = mockMvc.perform(post("/api/auth/admin/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(adminReq)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("ADMIN"))
                .andReturn();
        String adminToken = objectMapper.readTree(adminLogin.getResponse().getContentAsString()).get("token").asText();

        mockMvc.perform(get("/api/admin/overview")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.total_learners").isNumber());
    }

    @Test
    void testUnknownRouteAndUnsupportedMethodReturn404And405Not500() throws Exception {
        mockMvc.perform(get("/api/nonexistent/route"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));

        mockMvc.perform(get("/api/auth/login"))
                .andExpect(status().isMethodNotAllowed())
                .andExpect(jsonPath("$.status").value(405));
    }
}
