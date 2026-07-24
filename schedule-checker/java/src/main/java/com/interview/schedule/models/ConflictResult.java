package com.interview.schedule.models;

public class ConflictResult {
    private final String schedule1Id;
    private final String schedule1Title;
    private final String schedule2Id;
    private final String schedule2Title;
    private final String overlapStart;
    private final String overlapEnd;

    public ConflictResult(String schedule1Id, String schedule1Title,
                          String schedule2Id, String schedule2Title,
                          String overlapStart, String overlapEnd) {
        this.schedule1Id = schedule1Id;
        this.schedule1Title = schedule1Title;
        this.schedule2Id = schedule2Id;
        this.schedule2Title = schedule2Title;
        this.overlapStart = overlapStart;
        this.overlapEnd = overlapEnd;
    }

    public String getSchedule1Id() { return schedule1Id; }
    public String getSchedule1Title() { return schedule1Title; }
    public String getSchedule2Id() { return schedule2Id; }
    public String getSchedule2Title() { return schedule2Title; }
    public String getOverlapStart() { return overlapStart; }
    public String getOverlapEnd() { return overlapEnd; }
}