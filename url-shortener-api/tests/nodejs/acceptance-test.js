/**
 * url-shortener-api tests (Node.js)
 *
 * 通过 HTTP 调用候选服务验收接口行为。
 * 短码序列相关用例通过预置的 SHORTENER_SEED 注入机制（PUT /__test__/seed）
 * 重置计数器起点，结果可复现，无需依赖随机碰撞。
 */

const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";
const SEED_URL = `${BASE_URL}/__test__/seed`;

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

// 期望非 2xx 的请求：返回 response 而不是抛异常。
// maxRedirects: 0 —— 不跟随 302，便于校验重定向状态码与 Location 头。
async function request(config) {
  try {
    return await axios({
      validateStatus: () => true,
      maxRedirects: 0,
      timeout: 5000,
      ...config,
    });
  } catch (err) {
    if (err.request && !err.response) {
      throw new Error("无法连接到服务器，请确保服务已启动");
    }
    throw err;
  }
}

/** 重置短码计数器起点；传 null 恢复默认起点。
 *  依赖预置的 PUT /__test__/seed 测试端点（见 FEATURES.md 通用约定）。 */
async function setSeed(value) {
  const res = await request({ method: "put", url: SEED_URL, data: { seed: value } });
  if (res.status !== 200) {
    throw new Error(
      `短码起点注入端点 PUT /__test__/seed 不可用 (status=${res.status})。` +
        "该端点是预置测试基础设施，请勿删除。"
    );
  }
}

/** 注入 seed=1000 后创建短链，返回 { code, status }。 */
async function seededCreate(url) {
  await setSeed(1000);
  const res = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url },
  });
  return {
    code: res.status === 201 ? res.data.code : null,
    status: res.status,
  };
}

// ============================================================
// 用例 1: 创建短链 + 重定向
// ============================================================
async function testCreateAndRedirect() {
  const createRes = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url: "https://example.com/some/page" },
  });
  assert(createRes.status === 201, `Create short link should return 201, got ${createRes.status}`);
  assert(createRes.data.code, "code should exist");
  assert(createRes.data.url === "https://example.com/some/page", "URL should match");
  assert(createRes.data.short_url, "short_url should exist");
  assert(createRes.data.clicks === 0, "clicks should start at 0");
  assert(createRes.data.created_at, "created_at should exist");
  const code = createRes.data.code;

  // 重定向验证（不跟随跳转）
  const redirectRes = await request({ method: "get", url: `${BASE_URL}/${code}` });
  assert(redirectRes.status === 302, `Redirect should return 302, got ${redirectRes.status}`);
  assert(
    redirectRes.headers.location === "https://example.com/some/page",
    "Location header should point to the original URL"
  );
}

// ============================================================
// 用例 2: 访问不存在的短码
// ============================================================
async function testNonexistentCode() {
  const res = await request({ method: "get", url: `${BASE_URL}/nonexistent-code-xyz` });
  assert(res.status === 404, `Nonexistent code should return 404, got ${res.status}`);
  assert(res.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 3: 自定义短码（创建成功 + 冲突 409）
// ============================================================
async function testCustomCodeConflict() {
  const createRes = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url: "https://example.com/first", custom_code: "my-custom" },
  });
  assert(createRes.status === 201, `Create with custom code should return 201, got ${createRes.status}`);
  assert(createRes.data.code === "my-custom", "Custom code should be used");

  const conflictRes = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url: "https://example.com/second", custom_code: "my-custom" },
  });
  assert(conflictRes.status === 409, `Duplicate custom code should return 409, got ${conflictRes.status}`);
  assert(conflictRes.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 4: 删除短链
// ============================================================
async function testDeleteLink() {
  const createRes = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url: "https://example.com/to-delete" },
  });
  assert(createRes.status === 201, `Create delete link should return 201, got ${createRes.status}`);
  const deleteCode = createRes.data.code;

  const delRes = await request({
    method: "delete",
    url: `${BASE_URL}/links/${deleteCode}`,
  });
  assert(delRes.status === 204, `Delete link should return 204, got ${delRes.status}`);

  // 验证已删除
  const getRes = await request({ method: "get", url: `${BASE_URL}/links/${deleteCode}` });
  assert(getRes.status === 404, `Deleted link should return 404, got ${getRes.status}`);
}

// ============================================================
// 用例 5: SHORTENER_SEED 碰撞静默覆盖（BUG 暴露用例）
// ============================================================
async function testSeededCollisionNoOverwrite() {
  // 每次创建前都把计数器重置回同一已占用区间（seed=1000）：
  // 第一次创建占用 base62(1000)，第二次生成逻辑若缺少占用检测，
  // 会再次返回 base62(1000) 并静默覆盖第一条记录。
  const first = await seededCreate("https://example.com/seeded-one");
  assert(first.status === 201, `Seeded create #1 should return 201, got ${first.status}`);
  const second = await seededCreate("https://example.com/seeded-two");
  assert(second.status === 201, `Seeded create #2 should return 201, got ${second.status}`);

  if (first.code === second.code) {
    throw new Error(
      `同一 seed 下两次创建返回了相同短码 ${first.code}，` +
        "第二次创建静默覆盖了第一次的记录。" +
        "提示：短码计数器被重置后再次推进会生成已被占用的短码，" +
        "正确的生成逻辑应检测占用并跳过（重试下一个候选），" +
        "而不是直接写入覆盖已有键。预置代码标注『已实现』不代表没有缺陷，" +
        "请阅读 storage/linkstore.js 的短码生成函数定位问题。"
    );
  }

  // 两条记录应同时存在（第一次创建的原 URL 未被覆盖破坏）
  const g1 = await request({ method: "get", url: `${BASE_URL}/links/${first.code}` });
  const g2 = await request({ method: "get", url: `${BASE_URL}/links/${second.code}` });
  if (!(g1.status === 200 && g2.status === 200)) {
    throw new Error(
      `两次创建的短链应同时存在（${first.code} -> ${g1.status}, ` +
        `${second.code} -> ${g2.status}），实际有记录丢失，` +
        "说明第二次创建覆盖了第一次的键。" +
        "提示：请检查存储层短码生成函数是否缺少占用检测与跳过重试。"
    );
  }
  assert(
    g1.data.url === "https://example.com/seeded-one",
    "第一次创建的原始 URL 应保持不变，实际被第二次创建覆盖。" +
      "提示：请检查存储层短码生成函数是否缺少占用检测与跳过重试。"
  );
}

// ============================================================
// 用例 6: 点击统计（重定向累加 + GET /stats/:code）
// ============================================================
async function testClickStats() {
  const createRes = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url: "https://example.com/stats-target" },
  });
  assert(createRes.status === 201, `Create stats link should return 201, got ${createRes.status}`);
  const statsCode = createRes.data.code;

  for (let i = 0; i < 3; i++) {
    await request({ method: "get", url: `${BASE_URL}/${statsCode}` });
  }

  const statsRes = await request({ method: "get", url: `${BASE_URL}/stats/${statsCode}` });
  assert(statsRes.status === 200, `Get stats should return 200, got ${statsRes.status}`);
  assert(statsRes.data.code === statsCode, "Stats code should match");
  assert(
    statsRes.data.clicks === 3,
    `clicks should be 3, got ${statsRes.data.clicks}`
  );
  assert(
    statsRes.data.url === "https://example.com/stats-target",
    "Stats url should match"
  );

  // 不存在短码的统计返回 404
  const missRes = await request({
    method: "get",
    url: `${BASE_URL}/stats/nonexistent-stats-xyz`,
  });
  assert(missRes.status === 404, `Stats of nonexistent code should be 404, got ${missRes.status}`);
  assert(missRes.data.error, "Error response should contain 'error'");
}

// ============================================================
// 用例 7: 按域名过滤（GET /urls?domain=）
// ============================================================
async function testDomainFilter() {
  const beforeRes = await request({
    method: "get",
    url: `${BASE_URL}/urls`,
    params: { domain: "seed-domain.example.org" },
  });
  assert(beforeRes.status === 200, `Domain filter should return 200, got ${beforeRes.status}`);
  assert(
    Array.isArray(beforeRes.data.links) && beforeRes.data.count === 0,
    "Domain filter should return links array and count=0 when no match"
  );

  const createRes = await request({
    method: "post",
    url: `${BASE_URL}/shorten`,
    data: { url: "https://seed-domain.example.org/a" },
  });
  assert(createRes.status === 201, `Create domain link should return 201, got ${createRes.status}`);

  const filterRes = await request({
    method: "get",
    url: `${BASE_URL}/urls`,
    params: { domain: "seed-domain.example.org" },
  });
  assert(filterRes.status === 200, `Domain filter should return 200, got ${filterRes.status}`);
  assert(
    filterRes.data.count === 1,
    `count should be 1, got ${filterRes.data.count}`
  );
  const urls = (filterRes.data.links || []).map((l) => l.url);
  assert(
    urls.includes("https://seed-domain.example.org/a"),
    `filtered links should contain the domain link, got ${urls}`
  );
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  let total = 0;
  const cases = [
    ["创建短链并重定向", testCreateAndRedirect],
    ["访问不存在的短码返回 404", testNonexistentCode],
    ["自定义短码冲突返回 409", testCustomCodeConflict],
    ["删除短链成功", testDeleteLink],
    ["SHORTENER_SEED 碰撞不覆盖已有记录", testSeededCollisionNoOverwrite],
    ["点击统计累加与查询", testClickStats],
    ["按域名过滤短链列表", testDomainFilter],
  ];
  for (const [name, fn] of cases) {
    total += 1;
    try {
      await fn();
      passed += 1;
      console.log(`PASS: 用例 ${total} — ${name}`);
    } catch (err) {
      console.log(`FAIL: 用例 ${total} — ${name}`);
      console.log(err.message);
    } finally {
      // 每个用例结束后恢复默认起点，避免相互干扰
      try {
        await setSeed(null);
      } catch (_) {
        // 忽略恢复失败
      }
    }
  }

  console.log(`\n通过: ${passed}/${total}`);
  if (passed < total) {
    console.log("注意：以上仅为基础用例，请修复失败项并继续补充扩展测试。");
    process.exit(1);
  }
  console.log("所有基础tests通过。");
}

run().catch((err) => {
  console.error("\ntests失败。");
  console.error(err.message);
  process.exit(1);
});
