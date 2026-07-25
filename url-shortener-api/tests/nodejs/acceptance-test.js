const axios = require("axios");

const BASE_URL = process.env.BASE_URL || "http://localhost:3000";

// 不跟随 302 跳转，便于验证重定向状态码与 Location 头
const noRedirect = {
  maxRedirects: 0,
  validateStatus: (status) => status < 400 || status === 404 || status === 409,
};

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function run() {
  console.log(`Running acceptance tests against ${BASE_URL}\n`);
  let passed = 0;
  const total = 4;

  // ============================================================
  // 用例 1: 创建短链 + 重定向
  // ============================================================
  const createRes = await axios.post(`${BASE_URL}/shorten`, {
    url: "https://example.com/some/page",
  });
  assert(createRes.status === 201, "Create short link should return 201");
  assert(createRes.data.code, "code should exist");
  assert(
    createRes.data.url === "https://example.com/some/page",
    "URL should match"
  );
  assert(createRes.data.short_url, "short_url should exist");
  assert(createRes.data.clicks === 0, "clicks should start at 0");
  assert(createRes.data.created_at, "created_at should exist");
  const code = createRes.data.code;

  // 重定向验证（不跟随跳转）
  const redirectRes = await axios.get(`${BASE_URL}/${code}`, noRedirect);
  assert(redirectRes.status === 302, "Redirect should return 302");
  assert(
    redirectRes.headers.location === "https://example.com/some/page",
    "Location header should point to the original URL"
  );

  passed++;
  console.log("PASS: 用例 1 — 创建短链并重定向");

  // ============================================================
  // 用例 2: 访问不存在的短码
  // ============================================================
  const notFoundRes = await axios.get(
    `${BASE_URL}/nonexistent-code-xyz`,
    noRedirect
  );
  assert(notFoundRes.status === 404, "Nonexistent code should return 404");
  assert(notFoundRes.data.error, "Error response should contain 'error'");

  passed++;
  console.log("PASS: 用例 2 — 访问不存在的短码返回 404");

  // ============================================================
  // 用例 3: 自定义短码冲突
  // ============================================================
  const customRes = await axios.post(`${BASE_URL}/shorten`, {
    url: "https://example.com/first",
    custom_code: "my-custom",
  });
  assert(customRes.status === 201, "Create with custom code should return 201");
  assert(customRes.data.code === "my-custom", "Custom code should be used");

  const conflictRes = await axios.post(
    `${BASE_URL}/shorten`,
    {
      url: "https://example.com/second",
      custom_code: "my-custom",
    },
    noRedirect
  );
  assert(conflictRes.status === 409, "Duplicate custom code should return 409");
  assert(conflictRes.data.error, "Error response should contain 'error'");

  passed++;
  console.log("PASS: 用例 3 — 自定义短码冲突返回 409");

  // ============================================================
  // 用例 4: 删除短链
  // ============================================================
  const delCreateRes = await axios.post(`${BASE_URL}/shorten`, {
    url: "https://example.com/to-delete",
  });
  assert(delCreateRes.status === 201, "Create delete link should return 201");
  const deleteCode = delCreateRes.data.code;

  const delRes = await axios.delete(`${BASE_URL}/links/${deleteCode}`);
  assert(delRes.status === 204, "Delete link should return 204");

  // 验证已删除
  const getDeletedRes = await axios.get(
    `${BASE_URL}/links/${deleteCode}`,
    noRedirect
  );
  assert(getDeletedRes.status === 404, "Deleted link should return 404");

  passed++;
  console.log("PASS: 用例 4 — 删除短链成功");

  // ============================================================
  // 汇总
  // ============================================================
  console.log(`\n通过: ${passed}/${total}`);
  if (passed === total) {
    console.log("所有基础tests通过。");
  } else {
    console.log("注意：以上仅为基础用例，请继续补充扩展测试。");
    process.exit(1);
  }
}

run().catch((err) => {
  console.error("\ntests失败。");
  console.error(err.message);

  if (err.response) {
    console.error("Status:", err.response.status);
    console.error("Body:", JSON.stringify(err.response.data));
  } else if (err.request) {
    console.error("无法连接到服务器，请确保服务已启动");
  }

  process.exit(1);
});
