package com.interview.habit.models;

public class CheckIn {
    private final String habitName;
    private final String date;
    private final String note;

    public CheckIn(String habitName, String date, String note) {
        this.habitName = habitName;
        this.date = date;
        this.note = note != null ? note : "";
    }

    public String getHabitName() { return habitName; }
    public String getDate() { return date; }
    public String getNote() { return note; }
}