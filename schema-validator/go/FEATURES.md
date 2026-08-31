# 待实现功能清单（Go 版）

> 请阅读现有代码后，按以下需求补全校验引擎。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: 基础校验 — `Validate(schema, data)`
调用引擎 `Validate()` 对数据执行校验，返回 `ValidationResult`。合法数据返回 `IsValid=true` 及强转后的 `Data`；非法数据返回 `IsValid=false` 及全部错误（非短路）。

### F2: 类型强转 — `FieldDef{ExpectedType: "int"}`
对字符串 `"25"` 自动 strconv.Atoi 转型，转型失败才报类型错误。

### F3: optional 语义 — `FieldDef{Optional: true}`
可选字段缺失时填充 `Default`（默认 nil），不报错。

### F4: 嵌套 Schema — `FieldDef{NestedSchema: &addressSchema}`
递归校验嵌套对象，错误路径为 `address.city` 而非 `city`。


---

## 测试扩展

已提供 4 个基础测试用例。请扩展至 **8 个以上测试用例**，覆盖边界场景。

---

## 完成状态

- [] F1-F4 全部功能实现完毕
- [] 测试用例扩展至 >=8 个，全部通过
- [] 覆盖边界场景：非短路错误收集、类型强转（int/float/bool）、optional 缺失/None/必填、嵌套 Schema 路径
