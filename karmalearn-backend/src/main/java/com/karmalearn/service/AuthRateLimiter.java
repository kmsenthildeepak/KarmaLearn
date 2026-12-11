package com.karmalearn.service;

import com.karmalearn.exception.TooManyRequestsException;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.util.Deque;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentLinkedDeque;

/**
 * Lightweight sliding-window in-memory rate limiter for sensitive auth endpoints
 * (login, admin login, registration) to mitigate brute-force and automated abuse.
 */
@Component
public class AuthRateLimiter {

    private static final long WINDOW_SECONDS = 60;
    private static final int MAX_ATTEMPTS_PER_WINDOW = 25;
    private static final int MAX_TRACKED_KEYS = 4096;

    private final Map<String, Deque<Long>> requestWindows = new ConcurrentHashMap<>();

    public void checkLimit(String bucketKey) {
        long now = Instant.now().getEpochSecond();
        if (requestWindows.size() > MAX_TRACKED_KEYS) {
            requestWindows.entrySet().removeIf(entry -> {
                Deque<Long> q = entry.getValue();
                while (!q.isEmpty() && q.peekFirst() <= now - WINDOW_SECONDS) {
                    q.pollFirst();
                }
                return q.isEmpty();
            });
        }

        Deque<Long> timestamps = requestWindows.computeIfAbsent(bucketKey, k -> new ConcurrentLinkedDeque<>());
        synchronized (timestamps) {
            while (!timestamps.isEmpty() && timestamps.peekFirst() <= now - WINDOW_SECONDS) {
                timestamps.pollFirst();
            }
            if (timestamps.size() >= MAX_ATTEMPTS_PER_WINDOW) {
                throw new TooManyRequestsException(
                        "Too many authentication attempts. Please wait a minute before trying again."
                );
            }
            timestamps.addLast(now);
        }
    }
}
