package com.pixsion.priorauth;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class PriorAuthApplication {
    public static void main(String[] args) {
        SpringApplication.run(PriorAuthApplication.class, args);
    }
}
