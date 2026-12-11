package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.auth.LoginRequest;
import com.karmalearn.dto.learner.LearnerCreateRequest;
import com.karmalearn.entity.AssessmentSession;
import com.karmalearn.entity.DocumentRecord;
import com.karmalearn.entity.LearningCycle;
import com.karmalearn.entity.QuizSession;
import com.karmalearn.exception.AuthenticationException;
import com.karmalearn.repository.AssessmentSessionRepository;
import com.karmalearn.repository.DocumentRecordRepository;
import com.karmalearn.repository.LearnerRepository;
import com.karmalearn.repository.LearningCycleRepository;
import com.karmalearn.repository.QuizSessionRepository;
import com.karmalearn.repository.RevokedTokenRepository;
import com.karmalearn.service.AuthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.env.Environment;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.servlet.MockMvc;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class SecurityAuthorizationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private AuthService authService;

    @Autowired
    private AuthController authController;

    @Autowired
    private LearnerRepository learnerRepository;

    @Autowired
    private RevokedTokenRepository revokedTokenRepository;

    @Autowired
    private DocumentRecordRepository documentRecordRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private Environment environment;

    @Autowired
    private AssessmentSessionRepository assessmentSessionRepository;

    @Autowired
    private QuizSessionRepository quizSessionRepository;

    @Autowired
    private LearningCycleRepository learningCycleRepository;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    @Test
    void testMissingAuthorizationHeaderRejectedWith401AcrossAllProtectedEndpoints() throws Exception {
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001")).andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001/competencies")).andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001/history")).andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/learners")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"L-1\",\"name\":\"Test\",\"designation\":\"SO\",\"department\":\"FOD\",\"experienceYears\":1}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/learners/LEARNER-ARUN-001/onboarding")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"role\":\"Statistical Officer\",\"designation\":\"SO\",\"department\":\"FOD\",\"experienceYears\":1}"))
                .andExpect(status().isUnauthorized());

        mockMvc.perform(post("/api/assessments/generate")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"questionCount\":5}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/assessments/ASM-ANY")).andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/assessments/ASM-ANY/evaluate")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"answers\":{\"Q1\":0}}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/assessments/learner/LEARNER-ARUN-001")).andExpect(status().isUnauthorized());

        mockMvc.perform(post("/api/competencies/analyze")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\"}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/competencies/update")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learner_id\":\"LEARNER-ARUN-001\",\"competency\":\"Python\",\"previous_score\":10,\"quiz_accuracy\":80}"))
                .andExpect(status().isUnauthorized());

        mockMvc.perform(post("/api/learning/recommend")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\"}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/learning/cycle")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\"}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/learning/cycle/CYCLE-ANY")).andExpect(status().isUnauthorized());

        MockMultipartFile file = new MockMultipartFile("file", "sample.pdf", "application/pdf", "PDF".getBytes());
        mockMvc.perform(multipart("/api/documents/analyze").file(file)).andExpect(status().isUnauthorized());

        mockMvc.perform(post("/api/quizzes/generate")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"documentId\":\"DOC-1\",\"topic\":\"T\",\"competency\":\"Python\",\"difficulty\":\"easy\",\"questionCount\":5}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/quizzes/QUIZ-ANY")).andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/quizzes/QUIZ-ANY/evaluate")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"answers\":{\"Q1\":0}}"))
                .andExpect(status().isUnauthorized());

        mockMvc.perform(get("/api/admin/overview")).andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/auth/me")).andExpect(status().isUnauthorized());
    }

    @Test
    void testInvalidExpiredAndRevokedTokensRejectedWith401() throws Exception {
        // Malformed / invalid signature token
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001")
                        .header("Authorization", "Bearer invalid.jwt.token"))
                .andExpect(status().isUnauthorized());

        // Expired token
        String expired = authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", -60);
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001")
                        .header("Authorization", "Bearer " + expired))
                .andExpect(status().isUnauthorized());

        // Revoked token after logout
        String active = authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
        mockMvc.perform(post("/api/auth/logout")
                        .header("Authorization", "Bearer " + active))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001")
                        .header("Authorization", "Bearer " + active))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void testCrossLearnerAndAdminAccessBlockedWith403Forbidden() throws Exception {
        assessmentSessionRepository.save(AssessmentSession.builder()
                .assessmentId("ASM-SEC-ARUN-1")
                .learnerId("LEARNER-ARUN-001")
                .role("Statistical Officer")
                .department("Official Statistics")
                .totalQuestions(1)
                .status("GENERATED")
                .build());

        quizSessionRepository.save(QuizSession.builder()
                .quizId("QUIZ-SEC-ARUN-1")
                .learnerId("LEARNER-ARUN-001")
                .documentId("DOC-1")
                .topic("Charts")
                .competency("Data Visualization")
                .status("GENERATED")
                .totalQuestions(1)
                .build());

        learningCycleRepository.save(LearningCycle.builder()
                .cycleId("CYCLE-SEC-ARUN-1")
                .learnerId("LEARNER-ARUN-001")
                .cycleStatus("completed")
                .build());

        String elakkianToken = "Bearer " + authService.generateJwtToken(
                "LEARNER-ELAKKIAN-001", "elakkian@gmail.com", "LEARNER", 3600
        );

        // Elakkian must NOT read or mutate Arun's data
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001").header("Authorization", elakkianToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/assessments/ASM-SEC-ARUN-1").header("Authorization", elakkianToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/assessments/ASM-SEC-ARUN-1/evaluate")
                        .header("Authorization", elakkianToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"answers\":{\"Q1\":0}}"))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/quizzes/QUIZ-SEC-ARUN-1").header("Authorization", elakkianToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/quizzes/QUIZ-SEC-ARUN-1/evaluate")
                        .header("Authorization", elakkianToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"answers\":{\"Q1\":0}}"))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/learning/cycle/CYCLE-SEC-ARUN-1").header("Authorization", elakkianToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/competencies/update")
                        .header("Authorization", elakkianToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learner_id\":\"LEARNER-ARUN-001\",\"competency\":\"Python\",\"previous_score\":10,\"quiz_accuracy\":80}"))
                .andExpect(status().isForbidden());

        MockMultipartFile file = new MockMultipartFile("file", "notes.pdf", "application/pdf", "PDF".getBytes());
        mockMvc.perform(multipart("/api/documents/analyze")
                        .file(file)
                        .param("learnerId", "LEARNER-ARUN-001")
                        .header("Authorization", elakkianToken))
                .andExpect(status().isForbidden());

        // Learner must NOT access admin endpoints
        mockMvc.perform(get("/api/admin/overview").header("Authorization", elakkianToken))
                .andExpect(status().isForbidden());

        LearnerCreateRequest createReq = LearnerCreateRequest.builder()
                .learnerId("LEARNER-SEC-TEST")
                .name("Test User")
                .designation("Officer")
                .department("FOD")
                .experienceYears(2)
                .build();
        mockMvc.perform(post("/api/learners")
                        .header("Authorization", elakkianToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(createReq)))
                .andExpect(status().isForbidden());

        // Admin token IS permitted
        String adminToken = "Bearer " + authService.generateJwtToken(
                "ADMIN-001", "admin@karmalearn.gov.in", "ADMIN", 3600
        );
        mockMvc.perform(get("/api/admin/overview").header("Authorization", adminToken))
                .andExpect(status().isOk());
    }

    @Test
    void testPathTraversalUploadRejectedWith400() throws Exception {
        String arunToken = "Bearer " + authService.generateJwtToken(
                "LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600
        );
        MockMultipartFile evilFile = new MockMultipartFile(
                "file",
                "../../secret.pdf",
                "application/pdf",
                "PDF".getBytes()
        );
        mockMvc.perform(multipart("/api/documents/analyze")
                        .file(evilFile)
                        .param("learnerId", "LEARNER-ARUN-001")
                        .header("Authorization", arunToken))
                .andExpect(status().isBadRequest());
    }

    @Test
    void testLoginRateLimiterReturns429WhenThresholdExceeded() throws Exception {
        LoginRequest req = LoginRequest.builder()
                .username("nonexistent@domain.gov.in")
                .password("WrongPass")
                .build();
        String body = objectMapper.writeValueAsString(req);

        // Unique simulated IP so other tests on 127.0.0.1 are unaffected
        String clientIp = "203.0.113.77";
        for (int i = 0; i < 25; i++) {
            mockMvc.perform(post("/api/auth/login")
                            .header("X-Forwarded-For", clientIp)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isUnauthorized());
        }

        mockMvc.perform(post("/api/auth/login")
                        .header("X-Forwarded-For", clientIp)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.status").value(429));
    }

    @Test
    void testProductionSecretValidationFailsSafelyOnMissingOrInsecureConfig() {
        String strongSecret = "0123456789abcdef0123456789abcdef";
        String strongAiKey = "ai-internal-key-0123456789abcdef";

        // Missing/weak JWT secret in strict/production mode
        assertThrows(IllegalStateException.class, () ->
                AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn", "", "AdminPass@2026", strongAiKey));
        assertThrows(IllegalStateException.class, () ->
                AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn", "short", "AdminPass@2026", strongAiKey));

        // Missing admin password in production mode
        assertThrows(IllegalStateException.class, () ->
                AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn", strongSecret, "", strongAiKey));

        // Missing/weak AI internal key in production mode
        assertThrows(IllegalStateException.class, () ->
                AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn", strongSecret, "AdminPass@2026", ""));
        assertThrows(IllegalStateException.class, () ->
                AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn", strongSecret, "AdminPass@2026", "short-key"));

        // Disabling TLS on remote database URL
        assertThrows(IllegalStateException.class, () ->
                AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn?useSSL=false", strongSecret, "AdminPass@2026", strongAiKey));

        // Valid production settings pass
        AuthService.validateConfiguration(true, "jdbc:mysql://tidb.example:4000/karmalearn?useSSL=true", strongSecret, "AdminPass@2026", strongAiKey);
    }

    @Test
    void testPersistentJwtRevocationSurvivesRestartAndFailsClosedOnDbError() throws Exception {
        String fixedSecret = "persistent-revocation-secret-32-characters-long";

        AuthService beforeRestart = new AuthService(learnerRepository, revokedTokenRepository, passwordEncoder, objectMapper, environment);
        ReflectionTestUtils.setField(beforeRestart, "configuredJwtSecret", fixedSecret);
        ReflectionTestUtils.setField(beforeRestart, "jwtExpirationSeconds", 3600L);

        String jwt = beforeRestart.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
        assertEquals("LEARNER-ARUN-001", beforeRestart.parseAndVerifyJwt("Bearer " + jwt).learnerId());

        // Logout persists hashed token (never raw JWT) in DB
        beforeRestart.logout("Bearer " + jwt);
        assertFalse(revokedTokenRepository.existsByTokenHash(jwt));
        assertThrows(AuthenticationException.class, () -> beforeRestart.parseAndVerifyJwt("Bearer " + jwt));

        // Simulated application restart: brand new AuthService instance sharing DB repository
        AuthService afterRestart = new AuthService(learnerRepository, revokedTokenRepository, passwordEncoder, objectMapper, environment);
        ReflectionTestUtils.setField(afterRestart, "configuredJwtSecret", fixedSecret);
        ReflectionTestUtils.setField(afterRestart, "jwtExpirationSeconds", 3600L);

        assertThrows(AuthenticationException.class, () -> afterRestart.parseAndVerifyJwt("Bearer " + jwt));

        // Simulated DB error during revocation check must FAIL CLOSED (never accept token silently)
        RevokedTokenRepository failingRepo = mock(RevokedTokenRepository.class);
        when(failingRepo.existsByTokenHash(anyString())).thenThrow(new DataAccessResourceFailureException("DB down"));
        AuthService dbOutageAuth = new AuthService(learnerRepository, failingRepo, passwordEncoder, objectMapper, environment);
        ReflectionTestUtils.setField(dbOutageAuth, "configuredJwtSecret", fixedSecret);
        assertThrows(AuthenticationException.class, () -> dbOutageAuth.parseAndVerifyJwt("Bearer " + jwt));
    }

    @Test
    void testSpoofedXForwardedForIgnoredFromUntrustedPeerAndParsedRightmostThroughTrustedProxy() throws Exception {
        LoginRequest req = LoginRequest.builder()
                .username("nonexistent@domain.gov.in")
                .password("WrongPass")
                .build();
        String body = objectMapper.writeValueAsString(req);

        // 1. Direct untrusted peer cannot bypass rate limiter by rotating X-Forwarded-For
        for (int i = 0; i < 25; i++) {
            int lastOctet = i + 1;
            mockMvc.perform(post("/api/auth/login")
                            .with(r -> { r.setRemoteAddr("198.51.100.20"); return r; })
                            .header("X-Forwarded-For", "192.0.2." + lastOctet)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isUnauthorized());
        }
        mockMvc.perform(post("/api/auth/login")
                        .with(r -> { r.setRemoteAddr("198.51.100.20"); return r; })
                        .header("X-Forwarded-For", "192.0.2.250")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isTooManyRequests());

        // 2. Trusted private proxy (e.g., Render edge) ignores attacker-spoofed leftmost IP and selects rightmost client IP
        MockHttpServletRequest proxiedReq = new MockHttpServletRequest();
        proxiedReq.setRemoteAddr("10.0.5.12");
        proxiedReq.addHeader("X-Forwarded-For", "8.8.8.8, 203.0.113.88, 100.64.1.9");
        assertEquals("203.0.113.88", authController.extractClientIp(proxiedReq));

        // 3. IPv6 normalization produces canonical identical identity
        MockHttpServletRequest ipv6Full = new MockHttpServletRequest();
        ipv6Full.setRemoteAddr("2001:0db8:0000:0000:0000:0000:0000:0001");
        MockHttpServletRequest ipv6Short = new MockHttpServletRequest();
        ipv6Short.setRemoteAddr("2001:db8::1");
        assertEquals(authController.extractClientIp(ipv6Short), authController.extractClientIp(ipv6Full));
    }

    @Test
    void testAdminReadVsMutationPolicyEnforced() throws Exception {
        String adminToken = "Bearer " + authService.generateJwtToken(
                "ADMIN-001", "admin@karmalearn.gov.in", "ADMIN", 3600
        );

        // Admin read access allowed under explicit audit policy
        mockMvc.perform(get("/api/admin/overview").header("Authorization", adminToken))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001").header("Authorization", adminToken))
                .andExpect(status().isOk());

        // Admin MUST NOT impersonate learner to mutate learner workflows (403 Forbidden)
        mockMvc.perform(post("/api/learners/LEARNER-ARUN-001/onboarding")
                        .header("Authorization", adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"role\":\"Statistical Officer\",\"designation\":\"SO\",\"department\":\"FOD\",\"experienceYears\":3}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/assessments/generate")
                        .header("Authorization", adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"questionCount\":5}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/competencies/update")
                        .header("Authorization", adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learner_id\":\"LEARNER-ARUN-001\",\"competency\":\"Python\",\"previous_score\":10,\"quiz_accuracy\":80}"))
                .andExpect(status().isForbidden());

        MockMultipartFile validPdf = new MockMultipartFile("file", "notes.pdf", "application/pdf", "%PDF-1.4 content".getBytes());
        mockMvc.perform(multipart("/api/documents/analyze")
                        .file(validPdf)
                        .param("learnerId", "LEARNER-ARUN-001")
                        .header("Authorization", adminToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/quizzes/generate")
                        .header("Authorization", adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"documentId\":\"DOC-ANY\",\"topic\":\"Charts\",\"competency\":\"Data Visualization\",\"difficulty\":\"easy\",\"questionCount\":5}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/learning/cycle")
                        .header("Authorization", adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\"}"))
                .andExpect(status().isForbidden());
    }

    @Test
    void testDocumentOwnershipAndUploadSignatureValidation() throws Exception {
        String arunToken = "Bearer " + authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);

        // 1. Missing DocumentRecord rejected with 404
        mockMvc.perform(post("/api/quizzes/generate")
                        .header("Authorization", arunToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"documentId\":\"DOC-MISSING-404\",\"topic\":\"Charts\",\"competency\":\"Data Visualization\",\"difficulty\":\"easy\",\"questionCount\":5}"))
                .andExpect(status().isNotFound());

        // 2. Unowned/legacy DocumentRecord with blank learnerId rejected with 403
        documentRecordRepository.save(DocumentRecord.builder()
                .documentId("DOC-UNOWNED-01")
                .learnerId("")
                .filename("legacy.pdf")
                .fileType("pdf")
                .topicsJson("[\"Charts\"]")
                .competencyMappingsJson("[{\"competency\":\"Data Visualization\",\"confidence\":0.9}]")
                .build());
        mockMvc.perform(post("/api/quizzes/generate")
                        .header("Authorization", arunToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"documentId\":\"DOC-UNOWNED-01\",\"topic\":\"Charts\",\"competency\":\"Data Visualization\",\"difficulty\":\"easy\",\"questionCount\":5}"))
                .andExpect(status().isForbidden());

        // 3. Another learner's DocumentRecord rejected with 403
        documentRecordRepository.save(DocumentRecord.builder()
                .documentId("DOC-ELAKKIAN-01")
                .learnerId("LEARNER-ELAKKIAN-001")
                .filename("elakkian.pdf")
                .fileType("pdf")
                .topicsJson("[\"Charts\"]")
                .competencyMappingsJson("[{\"competency\":\"Data Visualization\",\"confidence\":0.9}]")
                .build());
        mockMvc.perform(post("/api/quizzes/generate")
                        .header("Authorization", arunToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"learnerId\":\"LEARNER-ARUN-001\",\"documentId\":\"DOC-ELAKKIAN-01\",\"topic\":\"Charts\",\"competency\":\"Data Visualization\",\"difficulty\":\"easy\",\"questionCount\":5}"))
                .andExpect(status().isForbidden());

        // 4. Executable payload masquerading as PDF rejected with 400
        MockMultipartFile forgedExe = new MockMultipartFile("file", "bad.pdf", "application/pdf", "MZ\u0090\u0000forged".getBytes());
        mockMvc.perform(multipart("/api/documents/analyze")
                        .file(forgedExe)
                        .param("learnerId", "LEARNER-ARUN-001")
                        .header("Authorization", arunToken))
                .andExpect(status().isBadRequest());
    }
}
