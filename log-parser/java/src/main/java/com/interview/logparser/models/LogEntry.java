package com.interview.logparser.models;

public record LogEntry(String timestamp, String level, String message, String source, String raw, boolean valid) {}
