package com.pixsion.priorauth.web;

import com.pixsion.priorauth.security.SeedUserStore;
import com.pixsion.priorauth.security.JwtService;
import com.pixsion.priorauth.web.Dtos.LoginRequest;
import com.pixsion.priorauth.web.Dtos.LoginResponse;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/auth")
public class AuthController {
    private final SeedUserStore users;
    private final JwtService jwt;

    public AuthController(SeedUserStore users, JwtService jwt) { this.users = users; this.jwt = jwt; }

    @PostMapping("/login")
    public ResponseEntity<?> login(@Valid @RequestBody LoginRequest in) {
        return users.authenticate(in.username(), in.password())
                .<ResponseEntity<?>>map(u -> ResponseEntity.ok(
                        new LoginResponse(jwt.issue(u.username(), u.role()), u.username(), u.role(), jwt.ttlSeconds())))
                .orElseGet(() -> ResponseEntity.status(401).body(new ApiError("Invalid username or password", null)));
    }
}
