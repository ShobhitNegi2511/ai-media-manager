package com.aimediamanager.models;

import java.util.List;

public class HealthResponse {
    public String status;
    public String name;
    public String version;
    public List<String> endpoints;

    // success = true when status == "ok"
    public boolean success = true;

    public boolean isOk() {
        return "ok".equals(status);
    }
}