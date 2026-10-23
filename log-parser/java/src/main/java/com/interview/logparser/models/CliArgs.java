package com.interview.logparser.models;

public record CliArgs(String command, String file, String level, String pattern, Integer limit, String interval) {}
