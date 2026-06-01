package com.aimediamanager.models;

public class GenerateRequest {
    public String topic;
    public String idea;

    public GenerateRequest(String topic, String idea) {
        this.topic = topic;
        this.idea = idea;
    }
}