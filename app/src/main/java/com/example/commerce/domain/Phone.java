package com.example.commerce.domain;

import jakarta.persistence.*;
import java.math.BigDecimal;

@Entity
@Table(name = "phones")
public class Phone {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String manufacturer;

    @Column(nullable = false)
    private String model;

    @Column(name = "retail_price_usd", nullable = false)
    private BigDecimal retailPriceUsd;

    @Column(name = "supports_5g", nullable = false)
    private boolean supports5g;

    public Phone() {}

    public Phone(String manufacturer, String model, BigDecimal retailPriceUsd, boolean supports5g) {
        this.manufacturer = manufacturer;
        this.model = model;
        this.retailPriceUsd = retailPriceUsd;
        this.supports5g = supports5g;
    }

    public Long getId() { return id; }
    public String getManufacturer() { return manufacturer; }
    public String getModel() { return model; }
    public BigDecimal getRetailPriceUsd() { return retailPriceUsd; }
    public boolean isSupports5g() { return supports5g; }
}
