package com.karmalearn.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.dto.auth.LoginRequest;
import com.karmalearn.dto.auth.LoginResponse;
import com.karmalearn.dto.auth.RegisterRequest;
import com.karmalearn.entity.Learner;
import com.karmalearn.entity.RevokedToken;
import com.karmalearn.exception.AuthenticationException;
import com.karmalearn.exception.ForbiddenException;
import com.karmalearn.repository.LearnerRepository;
import com.karmalearn.repository.RevokedTokenRepository;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.env.Environment;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Instant;
import java.util.*;

@Service
@RequiredArgsConstructor
public class AuthService {

    private static final Logger logger = LoggerFactory.getLogger(AuthService.class);
    private static final Base64.Encoder B64_URL_ENC = Base64.getUrlEncoder().withoutPadding();
    private static final Base64.Decoder B64_URL_DEC = Base64.getUrlDecoder();

    private final LearnerRepository learnerRepository;
    private final RevokedTokenRepository revokedTokenRepository;
    private final PasswordEncoder passwordEncoder;
    private final ObjectMapper objectMapper;
    private final Environment environment;

    @Value("${spring.datasource.url:}")
    private String datasourceUrl;

    @Value("${karmalearn.security.require-secrets:false}")
    private boolean requireSecrets;

    @Value("${karmalearn.jwt.secret:}")
    private String configuredJwtSecret;

    @Value("${karmalearn.jwt.expiration-seconds:86400}")
    private long jwtExpirationSeconds;

    @Value("${karmalearn.admin.username:admin@karmalearn.gov.in}")
    private String adminUsername;

    @Value("${karmalearn.admin.password:}")
    private String adminPassword;

    @Value("${karmalearn.ai.internal-key:}")
    private String aiInternalKey;

    @PostConstruct
    public void validateProductionConfiguration() {
        boolean isRender = "true".equalsIgnoreCase(environment.getProperty("RENDER", "false"));
        validateConfiguration(isRender || requireSecrets, datasourceUrl, configuredJwtSecret, adminPassword, aiInternalKey);
    }

    public static void validateConfiguration(
            boolean enforceStrict,
            String dbUrl,
            String jwtSecret,
            String adminPwd) {
        validateConfiguration(enforceStrict, dbUrl, jwtSecret, adminPwd, null, false);
    }

    public static void validateConfiguration(
            boolean enforceStrict,
            String dbUrl,
            String jwtSecret,
            String adminPwd,
            String aiKey) {
        validateConfiguration(enforceStrict, dbUrl, jwtSecret, adminPwd, aiKey, true);
    }

    private static void validateConfiguration(
            boolean enforceStrict,
            String dbUrl,
            String jwtSecret,
            String adminPwd,
            String aiKey,
            boolean checkAiKey) {
        boolean isRemoteDb = dbUrl != null && !dbUrl.isBlank()
                && !dbUrl.contains("localhost")
                && !dbUrl.contains("127.0.0.1")
                && !dbUrl.contains(":h2:");
        if (enforceStrict || isRemoteDb) {
            if (jwtSecret == null || jwtSecret.isBlank() || jwtSecret.trim().length() < 32) {
                throw new IllegalStateException(
                        "Production startup aborted: KARMALEARN_JWT_SECRET must be set with at least 32 characters."
                );
            }
            if (adminPwd == null || adminPwd.isBlank() || adminPwd.trim().length() < 8) {
                throw new IllegalStateException(
                        "Production startup aborted: KARMALEARN_ADMIN_PASSWORD must be set with at least 8 characters."
                );
            }
            if (checkAiKey && (aiKey == null || aiKey.isBlank() || aiKey.trim().length() < 16)) {
                throw new IllegalStateException(
                        "Production startup aborted: KARMALEARN_AI_INTERNAL_KEY must be set with at least 16 characters."
                );
            }
            if (isRemoteDb && dbUrl.toLowerCase(Locale.ROOT).contains("usessl=false")) {
                throw new IllegalStateException(
                        "Production startup aborted: TLS (useSSL=false) cannot be disabled for remote database connections."
                );
            }
        }
    }

    // Fallback ephemeral process key only when KARMALEARN_JWT_SECRET env var is unset locally
    private volatile byte[] fallbackKeyBytes;

    public record JwtClaims(String learnerId, String username, String accountRole, long expiresAtEpochSec) {}

    private byte[] getSigningKeyBytes() {
        if (configuredJwtSecret != null && !configuredJwtSecret.isBlank()) {
            try {
                MessageDigest digest = MessageDigest.getInstance("SHA-256");
                return digest.digest(configuredJwtSecret.getBytes(StandardCharsets.UTF_8));
            } catch (Exception e) {
                throw new IllegalStateException("Unable to derive JWT signing key", e);
            }
        }
        if (fallbackKeyBytes == null) {
            synchronized (this) {
                if (fallbackKeyBytes == null) {
                    byte[] random = new byte[32];
                    new java.security.SecureRandom().nextBytes(random);
                    fallbackKeyBytes = random;
                    logger.warn("KARMALEARN_JWT_SECRET not set; initialized ephemeral JVM-scoped JWT signing key for this instance.");
                }
            }
        }
        return fallbackKeyBytes;
    }

    public String generateJwtToken(String learnerId, String username, String accountRole, long ttlSeconds) {
        long now = Instant.now().getEpochSecond();
        long exp = now + ttlSeconds;
        try {
            String headerJson = "{\"alg\":\"HS256\",\"typ\":\"JWT\"}";
            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("sub", learnerId);
            payload.put("username", username);
            payload.put("accountRole", accountRole);
            payload.put("iat", now);
            payload.put("exp", exp);
            String payloadJson = objectMapper.writeValueAsString(payload);

            String encodedHeader = B64_URL_ENC.encodeToString(headerJson.getBytes(StandardCharsets.UTF_8));
            String encodedPayload = B64_URL_ENC.encodeToString(payloadJson.getBytes(StandardCharsets.UTF_8));
            String signingInput = encodedHeader + "." + encodedPayload;
            String signature = signHmacSha256(signingInput);
            return signingInput + "." + signature;
        } catch (Exception e) {
            throw new IllegalStateException("Failed to generate JWT token", e);
        }
    }

    private String signHmacSha256(String data) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        SecretKeySpec keySpec = new SecretKeySpec(getSigningKeyBytes(), "HmacSHA256");
        mac.init(keySpec);
        byte[] sigBytes = mac.doFinal(data.getBytes(StandardCharsets.UTF_8));
        return B64_URL_ENC.encodeToString(sigBytes);
    }

    public JwtClaims parseAndVerifyJwt(String authHeader) {
        if (authHeader == null || authHeader.isBlank()) {
            throw new AuthenticationException("Missing authorization token");
        }
        String token = authHeader.startsWith("Bearer ") ? authHeader.substring(7).trim() : authHeader.trim();
        if (token.isBlank()) {
            throw new AuthenticationException("Missing authorization token");
        }

        String[] parts = token.split("\\.");
        if (parts.length != 3) {
            throw new AuthenticationException("Invalid session token format");
        }

        String tokenHash = sha256Hex(token);
        boolean isRevoked;
        try {
            isRevoked = revokedTokenRepository.existsByTokenHash(tokenHash);
        } catch (Exception dbEx) {
            logger.error("Revocation store unavailable during token verification: {}", dbEx.getMessage());
            throw new AuthenticationException("Unable to verify session revocation status");
        }
        if (isRevoked) {
            throw new AuthenticationException("Session token has been logged out");
        }

        try {
            String signingInput = parts[0] + "." + parts[1];
            String expectedSig = signHmacSha256(signingInput);
            if (!MessageDigest.isEqual(
                    expectedSig.getBytes(StandardCharsets.UTF_8),
                    parts[2].getBytes(StandardCharsets.UTF_8))) {
                throw new AuthenticationException("Invalid session token signature");
            }

            byte[] payloadBytes = B64_URL_DEC.decode(parts[1]);
            JsonNode claims = objectMapper.readTree(payloadBytes);
            String sub = claims.path("sub").asText("");
            String username = claims.path("username").asText("");
            String accountRole = claims.path("accountRole").asText("LEARNER");
            long exp = claims.path("exp").asLong(0);

            if (sub.isBlank() || exp <= Instant.now().getEpochSecond()) {
                throw new AuthenticationException("Session token expired");
            }
            return new JwtClaims(sub, username, accountRole, exp);
        } catch (AuthenticationException ae) {
            throw ae;
        } catch (Exception e) {
            throw new AuthenticationException("Invalid or corrupted session token");
        }
    }

    private String sha256Hex(String input) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hashBytes = digest.digest(input.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hashBytes);
        } catch (Exception e) {
            throw new IllegalStateException("Unable to hash session token", e);
        }
    }

    public LoginResponse login(LoginRequest request) {
        if (request.getUsername() == null || request.getPassword() == null) {
            throw new AuthenticationException("Invalid username or password");
        }

        String normalizedUsername = request.getUsername().trim().toLowerCase(Locale.ROOT);
        Learner learner = learnerRepository.findByUsername(normalizedUsername)
                .orElseThrow(() -> new AuthenticationException("Invalid username or password"));

        if (learner.getPasswordHash() == null ||
                !passwordEncoder.matches(request.getPassword(), learner.getPasswordHash())) {
            throw new AuthenticationException("Invalid username or password");
        }

        String token = generateJwtToken(learner.getLearnerId(), learner.getUsername(), "LEARNER", jwtExpirationSeconds);
        logger.info("User {} logged in successfully. LearnerId: {}", learner.getUsername(), learner.getLearnerId());

        return LoginResponse.builder()
                .authenticated(true)
                .token(token)
                .learnerId(learner.getLearnerId())
                .name(learner.getName())
                .username(learner.getUsername())
                .role(learner.getRole())
                .designation(learner.getDesignation())
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .profileCompleted(Boolean.TRUE.equals(learner.getProfileCompleted()))
                .assessmentCompleted(Boolean.TRUE.equals(learner.getAssessmentCompleted()))
                .build();
    }

    public LoginResponse adminLogin(LoginRequest request) {
        if (request.getUsername() == null || request.getPassword() == null || adminPassword == null || adminPassword.isBlank()) {
            throw new AuthenticationException("Invalid admin credentials");
        }
        String normalized = request.getUsername().trim().toLowerCase(Locale.ROOT);
        if (!normalized.equalsIgnoreCase(adminUsername.trim()) || !constantTimeEquals(request.getPassword(), adminPassword)) {
            throw new AuthenticationException("Invalid admin credentials");
        }
        String token = generateJwtToken("ADMIN-001", normalized, "ADMIN", jwtExpirationSeconds);
        return LoginResponse.builder()
                .authenticated(true)
                .token(token)
                .learnerId("ADMIN-001")
                .name("MoSPI Cadre Administrator")
                .username(normalized)
                .role("ADMIN")
                .designation("System Administrator")
                .department("MoSPI Capacity Building Cell")
                .experienceYears(10)
                .profileCompleted(true)
                .assessmentCompleted(true)
                .build();
    }

    @Transactional
    public LoginResponse register(RegisterRequest request) {
        String normalizedUsername = request.getUsername().trim().toLowerCase(Locale.ROOT);
        if (learnerRepository.existsByUsername(normalizedUsername)) {
            throw new DataIntegrityViolationException("An account with email '" + normalizedUsername + "' already exists.");
        }

        String learnerId = "LEARNER-" + UUID.randomUUID().toString().replace("-", "").substring(0, 8).toUpperCase(Locale.ROOT);
        boolean hasRoleDetails = request.getRole() != null && !request.getRole().isBlank()
                && request.getDesignation() != null && !request.getDesignation().isBlank()
                && request.getDepartment() != null && !request.getDepartment().isBlank();

        Learner learner = Learner.builder()
                .learnerId(learnerId)
                .name(request.getName().trim())
                .username(normalizedUsername)
                .passwordHash(passwordEncoder.encode(request.getPassword()))
                .role(hasRoleDetails ? request.getRole().trim() : "Statistical Officer")
                .designation(request.getDesignation() != null && !request.getDesignation().isBlank()
                        ? request.getDesignation().trim()
                        : "Statistical Officer")
                .department(request.getDepartment() != null && !request.getDepartment().isBlank()
                        ? request.getDepartment().trim()
                        : "Official Statistics")
                .experienceYears(request.getExperienceYears() != null ? request.getExperienceYears() : 0)
                .profileCompleted(hasRoleDetails)
                .assessmentCompleted(false)
                .build();

        learnerRepository.save(learner);

        String token = generateJwtToken(learner.getLearnerId(), learner.getUsername(), "LEARNER", jwtExpirationSeconds);
        logger.info("Registered new learner '{}' ({})", learner.getUsername(), learner.getLearnerId());

        return LoginResponse.builder()
                .authenticated(true)
                .token(token)
                .learnerId(learner.getLearnerId())
                .name(learner.getName())
                .username(learner.getUsername())
                .role(learner.getRole())
                .designation(learner.getDesignation())
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .profileCompleted(Boolean.TRUE.equals(learner.getProfileCompleted()))
                .assessmentCompleted(false)
                .build();
    }

    @Transactional
    public void logout(String authHeader) {
        long now = Instant.now().getEpochSecond();
        revokedTokenRepository.deleteExpiredTokens(now);
        if (authHeader != null && !authHeader.isBlank()) {
            String cleanToken = authHeader.startsWith("Bearer ") ? authHeader.substring(7).trim() : authHeader.trim();
            if (!cleanToken.isBlank()) {
                long exp = extractExpOrDefault(cleanToken, now + jwtExpirationSeconds);
                String tokenHash = sha256Hex(cleanToken);
                if (!revokedTokenRepository.existsByTokenHash(tokenHash)) {
                    try {
                        revokedTokenRepository.save(RevokedToken.builder()
                                .tokenHash(tokenHash)
                                .expiresAtEpochSec(exp)
                                .build());
                    } catch (DataIntegrityViolationException ignoredConcurrent) {
                        // Already persisted concurrently
                    }
                }
            }
        }
    }

    private long extractExpOrDefault(String token, long defaultExp) {
        try {
            String[] parts = token.split("\\.");
            if (parts.length == 3) {
                JsonNode claims = objectMapper.readTree(B64_URL_DEC.decode(parts[1]));
                long parsedExp = claims.path("exp").asLong(0);
                if (parsedExp > 0) {
                    return parsedExp;
                }
            }
        } catch (Exception ignored) {
        }
        return defaultExp;
    }

    public Learner getAuthenticatedLearner(String authHeader) {
        JwtClaims claims = parseAndVerifyJwt(authHeader);
        if ("ADMIN".equalsIgnoreCase(claims.accountRole())) {
            return Learner.builder()
                    .learnerId(claims.learnerId())
                    .name("MoSPI Cadre Administrator")
                    .username(claims.username())
                    .role("ADMIN")
                    .designation("System Administrator")
                    .department("MoSPI Capacity Building Cell")
                    .experienceYears(10)
                    .profileCompleted(true)
                    .assessmentCompleted(true)
                    .build();
        }
        return learnerRepository.findByLearnerId(claims.learnerId())
                .orElseThrow(() -> new AuthenticationException("Learner account not found"));
    }

    public String resolveLearnerId(String authHeader) {
        return parseAndVerifyJwt(authHeader).learnerId();
    }

    private boolean constantTimeEquals(String provided, String expected) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] a = digest.digest(provided.getBytes(StandardCharsets.UTF_8));
            byte[] b = digest.digest(expected.getBytes(StandardCharsets.UTF_8));
            return MessageDigest.isEqual(a, b);
        } catch (Exception e) {
            return false;
        }
    }

    /**
     * Explicit Authorization Policy:
     * - READ access: Permitted for owning LEARNER (matching learnerId) or ADMIN audit access.
     * - MUTATION access: Permitted strictly for the owning LEARNER; ADMIN cannot impersonate a learner.
     */
    public void validateLearnerReadAccess(String authHeader, String requestedLearnerId) {
        JwtClaims claims = parseAndVerifyJwt(authHeader);
        if (requestedLearnerId == null || requestedLearnerId.isBlank()) {
            throw new ForbiddenException("Forbidden: target learnerId is required");
        }
        if ("ADMIN".equalsIgnoreCase(claims.accountRole())) {
            return;
        }
        if (!claims.learnerId().equalsIgnoreCase(requestedLearnerId)) {
            throw new ForbiddenException("Forbidden: unauthorized access to another learner's profile or records");
        }
    }

    public void validateLearnerMutationAccess(String authHeader, String requestedLearnerId) {
        JwtClaims claims = parseAndVerifyJwt(authHeader);
        if ("ADMIN".equalsIgnoreCase(claims.accountRole())) {
            throw new ForbiddenException("Forbidden: administrators cannot impersonate learners or mutate learner state");
        }
        if (requestedLearnerId == null || requestedLearnerId.isBlank()
                || !claims.learnerId().equalsIgnoreCase(requestedLearnerId)) {
            throw new ForbiddenException("Forbidden: unauthorized access to another learner's profile or records");
        }
    }

    public void validateLearnerAccess(String authHeader, String requestedLearnerId) {
        validateLearnerReadAccess(authHeader, requestedLearnerId);
    }

    public void validateAdminAccess(String authHeader) {
        JwtClaims claims = parseAndVerifyJwt(authHeader);
        if (!"ADMIN".equalsIgnoreCase(claims.accountRole())) {
            throw new ForbiddenException("Forbidden: administrator role required for this endpoint");
        }
    }
}
