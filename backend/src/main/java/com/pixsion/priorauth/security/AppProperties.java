package com.pixsion.priorauth.security;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app")
public record AppProperties(Jwt jwt, Agent agent, SeedUsers seedUsers, Cors cors) {
    public record Jwt(String secret, long ttlMinutes) {}
    public record Agent(String baseUrl, String apiKey, int connectTimeoutMs, int readTimeoutMs) {}
    public record SeedUsers(String requesterPassword, String reviewerPassword) {}
    public record Cors(String allowedOrigin) {}
}
