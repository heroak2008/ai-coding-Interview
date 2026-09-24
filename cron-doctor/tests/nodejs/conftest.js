/**
 * Trusted fixtures for the interviewer-side acceptance tests.
 *
 * 提供 TempCrontab 类，创建包含固定 crontab 的临时文件，
 * 覆盖所有陷阱。
 */

const fs = require("fs");
const os = require("os");
const path = require("path");

class TempCrontab {
    /** 创建包含固定 crontab 的临时文件。7 个条目覆盖所有陷阱。 */
    constructor() {
        this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "cron_doctor_test_"));
        this.filepath = path.join(this.tmpdir, "test.crontab");
    }

    /** 写入 crontab 文件 */
    setup() {
        fs.writeFileSync(this.filepath, TempCrontab.CONTENT, "utf-8");
        return this;
    }

    /** 清理临时目录 */
    teardown() {
        fs.rmSync(this.tmpdir, { recursive: true, force: true });
    }
}

TempCrontab.CONTENT = `\
# daily backup at 2am
0 2 * * * /usr/bin/backup.sh
# weekday 9am report (range 1-5)
0 9 * * 1-5 /usr/bin/report.sh
# every 15 min health check (step */15)
*/15 * * * * /usr/bin/check.sh
# monthly on 1st
0 0 1 * * /usr/bin/cleanup.sh
# never fires: Feb 30
0 0 30 2 * /bin/echo never
# OR semantics: 9am on 13th OR Monday
0 9 13 * 1 /usr/bin/or-test.sh
# @daily macro
@daily /usr/bin/daily.sh
`;

// 基准时间（UTC），用于可复现的触发时间断言
const BASE_FROM = "2026-01-01T00:00:00Z";

module.exports = { TempCrontab, BASE_FROM };
