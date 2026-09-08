package com.interview.habit.commands;

import com.interview.habit.storage.HabitStore;

public class HabitCommands {

    static HabitStore store = HabitStore.getInstance();

    public static void setStore(HabitStore s) {
        store = s;
    }

    // ================================================================
    // F1: add — 添加习惯
    // ================================================================
    public static void cmdAdd(java.util.Map<String, String> args) {
        // TODO: implement

    }

    // ================================================================
    // F2/F3: checkin — 打卡
    // ================================================================
    public static void cmdCheckin(java.util.Map<String, String> args) {
        // TODO: implement

    }

    // ================================================================
    // F4/F5: streak — 连续天数
    // ================================================================
    public static void cmdStreak(java.util.Map<String, String> args) {
        // TODO: implement

    }

    // ================================================================
    // F6: report — 统计报告
    // ================================================================
    public static void cmdReport(java.util.Map<String, String> args) {
        // TODO: implement

    }
}
