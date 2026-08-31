package main

import (
	"fmt"
	"testing"

	"schema-validator/engine"
	"schema-validator/models"
	"schema-validator/validators"
)

// 注意：当前 Validate() 为 stub 实现，基础用例会检测到 "not_implemented"。
// 候选人补全 Validate() 后，这些用例应全部通过。

func TestValidData(t *testing.T) {
	schema := models.NewSchema(map[string]models.FieldDef{
		"name": {ExpectedType: "string", Validators: []models.ValidatorFn{validators.MinLen(1)}},
		"age":  {ExpectedType: "int", Validators: []models.ValidatorFn{validators.MinValue(0)}},
	}, "")

	result := engine.Validate(schema, map[string]any{"name": "Alice", "age": 25})
	if !result.IsValid {
		t.Fatalf("expected valid, got errors: %v", result.Errors)
	}
	if result.Data["name"] != "Alice" {
		t.Errorf("name should be Alice, got %v", result.Data["name"])
	}
	fmt.Println("PASS: 用例 1 — 合法数据校验通过")
}

func TestCollectAllErrors(t *testing.T) {
	schema := models.NewSchema(map[string]models.FieldDef{
		"name": {ExpectedType: "string", Validators: []models.ValidatorFn{validators.MinLen(1)}},
		"age":  {ExpectedType: "int", Validators: []models.ValidatorFn{validators.MinValue(0)}},
	}, "")

	result := engine.Validate(schema, map[string]any{"name": "", "age": -1})
	if result.IsValid {
		t.Fatal("expected invalid")
	}
	if len(result.Errors) != 2 {
		t.Fatalf("expected 2 errors, got %d: %v", len(result.Errors), result.Errors)
	}
	fmt.Println("PASS: 用例 2 — 收集全部错误（非短路）")
}

func TestTypeCoercion(t *testing.T) {
	schema := models.NewSchema(map[string]models.FieldDef{
		"name": {ExpectedType: "string", Validators: []models.ValidatorFn{validators.MinLen(1)}},
		"age":  {ExpectedType: "int", Validators: []models.ValidatorFn{validators.MinValue(0)}},
	}, "")

	result := engine.Validate(schema, map[string]any{"name": "Bob", "age": "30"})
	if !result.IsValid {
		t.Fatalf("type coercion should pass, got errors: %v", result.Errors)
	}
	age, ok := result.Data["age"].(int)
	if !ok || age != 30 {
		t.Errorf("age should be int 30, got %v (%T)", result.Data["age"], result.Data["age"])
	}
	fmt.Println("PASS: 用例 3 — 类型强转")
}

func TestOptionalFieldMissing(t *testing.T) {
	schema := models.NewSchema(map[string]models.FieldDef{
		"name": {ExpectedType: "string", Validators: []models.ValidatorFn{validators.MinLen(1)}},
		"tags": {ExpectedType: "slice", Optional: true},
	}, "")

	result := engine.Validate(schema, map[string]any{"name": "Alice"})
	if !result.IsValid {
		t.Fatalf("optional field missing should pass, got errors: %v", result.Errors)
	}
	if result.Data["tags"] != nil {
		t.Errorf("missing optional field should be nil, got %v", result.Data["tags"])
	}
	fmt.Println("PASS: 用例 4 — optional 字段缺失")
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）
