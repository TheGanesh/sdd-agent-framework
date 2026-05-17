package com.example.commerce.domain;

import jakarta.persistence.*;
import java.math.BigDecimal;

@Entity
@Table(name = "plans")
public class Plan {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String name;

    @Column(name = "monthly_price_usd", nullable = false)
    private BigDecimal monthlyPriceUsd;

    @Column(name = "data_gb", nullable = false)
    private int dataGb;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private PlanType type;

    @Column(name = "requires_5g", nullable = false)
    private boolean requires5g;

    public Plan() {}

    public Plan(String name, BigDecimal monthlyPriceUsd, int dataGb, PlanType type, boolean requires5g) {
        this.name = name;
        this.monthlyPriceUsd = monthlyPriceUsd;
        this.dataGb = dataGb;
        this.type = type;
        this.requires5g = requires5g;
    }

    public Long getId() { return id; }
    public String getName() { return name; }
    public BigDecimal getMonthlyPriceUsd() { return monthlyPriceUsd; }
    public int getDataGb() { return dataGb; }
    public PlanType getType() { return type; }
    public boolean isRequires5g() { return requires5g; }
}
