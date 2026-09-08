package com.interview.gpa.commands;

import com.interview.gpa.storage.GPAStore;

import java.util.Map;

public class GpaCommands {

    private static GPAStore store = GPAStore.getInstance();

    public static void setStore(GPAStore s) {
        store = s;
    }

    // ================================================================
    // F1/F2: calc — 计算 GPA
    // ================================================================
    public static void cmdCalc(Map<String, String> args) {
        // TODO: implement

    }

    // ================================================================
    // F3: detail — 逐门课展示
    // ================================================================
    public static void cmdDetail(Map<String, String> args) {
        // TODO: implement

    }

    // ================================================================
    // F4: predict — 预测 GPA
    // ================================================================
    public static void cmdPredict(Map<String, String> args) {
        // TODO: implement

    }

    // ================================================================
    // F5/F6: rank — 多学期排序
    // ================================================================
    public static void cmdRank(Map<String, String> args) {
        // TODO: implement

    }
}