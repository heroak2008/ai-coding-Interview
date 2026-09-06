# 待实现功能清单

> 请阅读现有代码后，按以下需求补全校验引擎和公共 API。
> 每完成一项请勾选 `[x]`。

---

## 功能列表

### F1: 基础校验 — `validate(schema, data)` 
调用存储层 `validate()` 对数据执行校验，返回 `ValidationResult`。合法数据返回 `is_valid=True` 及强转后的 `data`；非法数据返回 `is_valid=False` 及全部错误（非短路）。

### F2: 类型强转 — `FieldDef(expected_type=int)` 
`FieldDef(int)` 对字符串 `"25"` 自动 int() 转型，转型失败才报类型错误。不做转型的校验库会拒绝合法的表单输入（HTTP 表单全部是字符串）。

### F3: optional 语义 — `FieldDef(optional=True)` 
可选字段缺失时填充 `default`（默认 None），不报错。字段存在但值为 None 时不触发校验（视为"显式未提供"）。必填字段缺失报 `required` 错误。

### F4: 嵌套 Schema — `FieldDef(nested_schema=address_schema)` 
递归校验嵌套对象，错误路径为 `address.city` 而非 `city`。嵌套校验错误通过 `f"{field_name}.{err.field_path}"` 拼接路径。


---

## 测试扩展

已提供 4 个基础tests（在 `tests/python/` 目录）。

请在本项目中至少扩展至 **8 个以上测试用例**，覆盖边界场景，特别是：
- 错误收集（非短路）：多个字段同时非法时收集全部错误
- 类型强转：字符串 "30" 转为 int 30
- optional 缺失：缺失字段填充 None
- 嵌套 Schema：错误路径包含父字段名


---

## 完成状态

- [] F1-F4 全部功能实现完毕
- [] 测试用例扩展至 >=8 个，全部通过
- [] 覆盖边界场景：非短路错误收集、类型强转（int/float/bool）、optional 缺失/None/必填、嵌套 Schema 路径
