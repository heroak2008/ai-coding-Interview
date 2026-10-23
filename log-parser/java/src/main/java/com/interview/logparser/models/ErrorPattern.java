package com.interview.logparser.models;

import java.util.List;

public record ErrorPattern(String pattern, int count, List<String> sampleMessages) {}
