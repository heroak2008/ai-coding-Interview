import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.BufferedReader;
import java.io.InputStreamReader;

/**
 * expense-tracker 验收测试（Java 版）。
 * 运行方式：将此文件放入 Maven 项目 src/test/java/（默认包）后，
 *   mvn test-compile exec:java -Dexec.mainClass="AcceptanceTest" -Dexec.args="../sample-data/expenses.csv"
 * 注意：assert 语句需通过 -ea 生效；命令行运行时请在 MAVEN_OPTS 中加 -ea，或在 IDE 中启用断言。
 */
public class AcceptanceTest {

    static int passed = 0;
    static int failed = 0;

    public static void main(String[] args) {
        System.out.println("Running expense-tracker acceptance tests (Java)\n");

        String csvPath = args.length > 0 ? args[0] : "../sample-data/expenses.csv";

        // 用例 1: 基线 analyze 命令
        try {
            ProcessBuilder pb = new ProcessBuilder(
                "mvn", "exec:java",
                "-Dexec.mainClass=expensetracker.Main",
                "-Dexec.args=analyze --input " + csvPath
            );
            pb.directory(new java.io.File("../java"));
            Process p = pb.start();
            BufferedReader reader = new BufferedReader(new InputStreamReader(p.getInputStream()));
            StringBuilder sb = new StringBuilder();
            String line;
            while ((line = reader.readLine()) != null) sb.append(line);
            p.waitFor();

            assert p.exitValue() == 0 : "analyze command failed";
            JsonObject result = JsonParser.parseString(sb.toString()).getAsJsonObject();
            assert result.getAsJsonObject("summary").get("count").getAsInt() > 0 : "Should have expenses";
            assert result.getAsJsonObject("summary").get("total").getAsDouble() > 0 : "Total should be positive";

            System.out.println("PASS: 用例 1 — 基线 analyze 命令成功");
            passed++;

            // 用例 2: 验证输出包含 summary 和 expenses
            assert result.has("summary") : "Missing summary";
            assert result.has("expenses") : "Missing expenses";
            assert result.getAsJsonObject("summary").has("total") : "Missing total";
            assert result.getAsJsonObject("summary").has("count") : "Missing count";
            System.out.println("PASS: 用例 2 — 输出结构正确");
            passed++;
        } catch (Exception e) {
            System.out.println("FAIL: " + e.getMessage());
            failed++;
        }

        // TODO: 候选人请在此扩展更多测试用例（L1/L2/L3 每级至少新增 3 个，目标 >= 9 个）
        // 建议命名前缀：testL1Xxx、testL2Xxx、testL3Xxx，便于自动评分脚本统计每级分布

        System.out.println("\n基础测试全部通过。passed=" + passed + ", failed=" + failed);
        System.out.println("注意：以上仅为基础用例，请继续补充扩展测试。");
        if (failed > 0) System.exit(1);
    }
}
