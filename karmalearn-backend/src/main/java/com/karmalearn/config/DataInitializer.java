package com.karmalearn.config;

import com.karmalearn.entity.CompetencyProfile;
import com.karmalearn.entity.Learner;
import com.karmalearn.repository.CompetencyProfileRepository;
import com.karmalearn.repository.LearnerRepository;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.core.env.Environment;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

@Component
@ConditionalOnProperty(name = "karmalearn.demo.seed-enabled", havingValue = "true", matchIfMissing = false)
@RequiredArgsConstructor
public class DataInitializer implements CommandLineRunner {

    private static final Logger logger = LoggerFactory.getLogger(DataInitializer.class);

    private final LearnerRepository learnerRepository;
    private final CompetencyProfileRepository competencyProfileRepository;
    private final PasswordEncoder passwordEncoder;
    private final Environment environment;

    @Value("${karmalearn.demo.password:}")
    private String demoSeedPassword;

    @Override
    public void run(String... args) {
        if ("true".equalsIgnoreCase(environment.getProperty("RENDER", "false"))) {
            logger.warn("Refusing demo learner seeding in Render production environment.");
            return;
        }
        if (demoSeedPassword == null || demoSeedPassword.isBlank()) {
            logger.warn("karmalearn.demo.seed-enabled=true but karmalearn.demo.password is unset; skipping demo seeding.");
            return;
        }
        seedArunLegacyDemo();
        seedSixDemoLearners();
    }

    private void seedArunLegacyDemo() {
        final String learnerId = "LEARNER-ARUN-001";
        final String username = "arun@gmail.com";

        if (!learnerRepository.existsByLearnerId(learnerId)) {
            logger.info("Seeding legacy demo learner: Arun Kumar ({})", learnerId);

            Learner arun = Learner.builder()
                    .learnerId(learnerId)
                    .name("Arun Kumar")
                    .username(username)
                    .passwordHash(passwordEncoder.encode(demoSeedPassword))
                    .role("Statistical Officer")
                    .designation("Statistical Officer")
                    .department("Official Statistics")
                    .experienceYears(4)
                    .profileCompleted(true)
                    .assessmentCompleted(true)
                    .build();
            learnerRepository.save(arun);

            Map<String, Double> baselineCompetencies = Map.of(
                    "Statistical Analysis", 72.0,
                    "Data Visualization", 45.0,
                    "Python", 38.0,
                    "Data Management", 65.0,
                    "Digital Governance", 55.0,
                    "Communication", 78.0
            );

            for (Map.Entry<String, Double> entry : baselineCompetencies.entrySet()) {
                CompetencyProfile profile = CompetencyProfile.builder()
                        .learnerId(learnerId)
                        .competency(entry.getKey())
                        .score(entry.getValue())
                        .build();
                competencyProfileRepository.save(profile);
            }
            logger.info("Legacy demo learner Arun Kumar seeded successfully.");
        } else {
            // Update Arun with credentials and completion flags if missing
            learnerRepository.findByLearnerId(learnerId).ifPresent(arun -> {
                boolean updated = false;
                if (arun.getUsername() == null) {
                    arun.setUsername(username);
                    updated = true;
                }
                if (arun.getPasswordHash() == null) {
                    arun.setPasswordHash(passwordEncoder.encode(demoSeedPassword));
                    updated = true;
                }
                if (arun.getRole() == null) {
                    arun.setRole("Statistical Officer");
                    updated = true;
                }
                if (arun.getProfileCompleted() == null) {
                    arun.setProfileCompleted(true);
                    updated = true;
                }
                if (arun.getAssessmentCompleted() == null) {
                    arun.setAssessmentCompleted(true);
                    updated = true;
                }
                if (updated) {
                    learnerRepository.save(arun);
                }
            });
        }
    }

    private void seedSixDemoLearners() {
        record DemoAccount(String learnerId, String name, String username) {}

        List<DemoAccount> demoAccounts = List.of(
                new DemoAccount("LEARNER-DEEPAK-001", "Deepak S", "kmsenthildeepak@gmail.com"),
                new DemoAccount("LEARNER-ELAKKIAN-001", "Elakkian S", "elakkian@gmail.com"),
                new DemoAccount("LEARNER-DIVYA-001", "Divya K M", "divya@gmail.com"),
                new DemoAccount("LEARNER-CHANDRU-001", "Chandru M", "chandru@gmail.com"),
                new DemoAccount("LEARNER-VELMANI-001", "Velmani", "velmani@gmail.com"),
                new DemoAccount("LEARNER-AJAY-001", "Ajay C P", "ajay@gmail.com")
        );

        String encodedPassword = passwordEncoder.encode(demoSeedPassword);

        for (DemoAccount acc : demoAccounts) {
            if (!learnerRepository.existsByLearnerId(acc.learnerId()) &&
                !learnerRepository.existsByUsername(acc.username())) {
                logger.info("Seeding first-time demo learner: {} ({})", acc.name(), acc.username());

                Learner learner = Learner.builder()
                        .learnerId(acc.learnerId())
                        .name(acc.name())
                        .username(acc.username())
                        .passwordHash(encodedPassword)
                        .role(null)
                        .designation("Pending Onboarding")
                        .department("Pending Onboarding")
                        .experienceYears(0)
                        .profileCompleted(false)
                        .assessmentCompleted(false)
                        .build();

                learnerRepository.save(learner);
            }
        }
    }
}
