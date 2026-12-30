package com.pixsion.priorauth.security;

import java.util.Map;
import java.util.Optional;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

/** Three seeded test accounts. In a real system this is an identity provider (OIDC / SSO), not application code. */
@Component
public class SeedUserStore {
    public record User(String username, String passwordHash, String role) {}

    private final Map<String, User> users;
    private final PasswordEncoder encoder;

    public SeedUserStore(AppProperties props, PasswordEncoder encoder) {
        this.encoder = encoder;
        this.users = Map.of(
                "requester", new User("requester", encoder.encode(props.seedUsers().requesterPassword()), "REQUESTER"),
                "reviewer", new User("reviewer", encoder.encode(props.seedUsers().reviewerPassword()), "REVIEWER"),
                "requester2", new User("requester2", encoder.encode(props.seedUsers().requesterPassword()), "REQUESTER"));
    }

    public Optional<User> authenticate(String username, String password) {
        User u = username == null ? null : users.get(username.toLowerCase());
        // Always run one hash comparison so a wrong username and a wrong password take similar time.
        String hash = u != null ? u.passwordHash() : users.get("requester").passwordHash();
        boolean ok = encoder.matches(password == null ? "" : password, hash);
        return ok && u != null ? Optional.of(u) : Optional.empty();
    }
}
