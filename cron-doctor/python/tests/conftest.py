"""测试辅助工具

提供 TempCrontab 上下文管理器，创建包含固定 crontab 的临时文件，
覆盖所有陷阱（通配符 / 范围 / 步进 / 月日宏 / 2月30 无效 / 日周 OR / @宏）。
"""

import shutil
import sys
import tempfile
from pathlib import Path

# 将项目 python 目录加入 path 以便导入 storage 模块
_PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(_PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJECT_DIR))


class TempCrontab:
    """创建包含固定 crontab 的临时文件。

    7 个条目覆盖：
      1. 0 2 * * *        daily backup（通配符）
      2. 0 9 * * 1-5      weekday report（dow 范围）
      3. */15 * * * *     health check（步进）
      4. 0 0 1 * *        monthly cleanup（dom）
      5. 0 0 30 2 *       never fires（Feb 30 无效）
      6. 0 9 13 * 1       OR test（13 号 OR 周一）
      7. @daily           macro
    """

    CONTENT = """\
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
"""

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="cron_doctor_test_"))
        self.filepath = self.tmpdir / "test.crontab"

    def __enter__(self):
        self.filepath.write_text(self.CONTENT, encoding="utf-8")
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)


# 基准时间（UTC），用于可复现的触发时间断言
BASE_FROM = "2026-01-01T00:00:00Z"
