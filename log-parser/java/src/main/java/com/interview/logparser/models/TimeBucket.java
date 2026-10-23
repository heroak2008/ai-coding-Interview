package com.interview.logparser.models;

public record TimeBucket(String interval, String start, String end, int count) {}
