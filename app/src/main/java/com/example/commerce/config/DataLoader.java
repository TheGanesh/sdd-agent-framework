package com.example.commerce.config;

import com.example.commerce.domain.*;
import com.example.commerce.repository.CustomerRepository;
import com.example.commerce.repository.PhoneRepository;
import com.example.commerce.repository.PlanRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.math.BigDecimal;

@Configuration
public class DataLoader {

    @Bean
    CommandLineRunner seed(PlanRepository plans, PhoneRepository phones, CustomerRepository customers) {
        return args -> {
            if (plans.count() == 0) {
                plans.save(new Plan("Unlimited 5G", new BigDecimal("85.00"), 999, PlanType.POSTPAID, true));
                plans.save(new Plan("Standard 4G", new BigDecimal("45.00"), 50, PlanType.POSTPAID, false));
                plans.save(new Plan("Prepaid Starter", new BigDecimal("25.00"), 10, PlanType.PREPAID, false));
            }
            if (phones.count() == 0) {
                phones.save(new Phone("Apple", "iPhone 15 Pro", new BigDecimal("999.00"), true));
                phones.save(new Phone("Samsung", "Galaxy S24", new BigDecimal("899.00"), true));
                phones.save(new Phone("Nokia", "G22", new BigDecimal("199.00"), false));
            }
            if (customers.count() == 0) {
                customers.save(new Customer("Alice Anderson", "alice@example.com", 80));
                customers.save(new Customer("Bob Baker", "bob@example.com", 45));
                customers.save(new Customer("Carla Chen", "carla@example.com", 90));
            }
        };
    }
}
