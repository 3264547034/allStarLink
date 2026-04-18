package com.allstarlink.dashboard;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class AllStarLinkDashboardApplication {

    public static void main(String[] args) {
        SpringApplication.run(AllStarLinkDashboardApplication.class, args);
    }
}
