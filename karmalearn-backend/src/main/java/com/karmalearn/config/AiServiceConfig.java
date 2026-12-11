package com.karmalearn.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

import java.time.Duration;

@Configuration
public class AiServiceConfig {

    @Value("${karmalearn.ai.base-url:http://127.0.0.1:8000}")
    private String baseUrl;

    @Value("${karmalearn.ai.connect-timeout-seconds:10}")
    private int connectTimeoutSeconds;

    @Value("${karmalearn.ai.read-timeout-seconds:60}")
    private int readTimeoutSeconds;

    @Value("${karmalearn.ai.internal-key:}")
    private String internalServiceKey;

    @Bean
    public RestClient aiRestClient() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(connectTimeoutSeconds));
        factory.setReadTimeout(Duration.ofSeconds(readTimeoutSeconds));

        RestClient.Builder builder = RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(factory);
        if (internalServiceKey != null && !internalServiceKey.isBlank()) {
            builder.defaultHeader("X-Internal-Service-Key", internalServiceKey.trim());
        }
        return builder.build();
    }
}
