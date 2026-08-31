package engine

// 校验引擎
//
// 核心校验逻辑：类型强转、错误收集（非短路）、嵌套路径、optional 语义。
// 辅助函数已实现，核心函数 Validate() 需要补全。
//
// 关键设计说明（实现前必读）：
// - Validate() 收集所有错误后返回，不短路。调用者可一次看到全部问题。
// - 类型强转：FieldDef{ExpectedType:"int"} 对字符串 "25" 自动 strconv.Atoi 转型，
//   转型失败才报类型错误。
// - optional 语义：可选字段缺失时填充 Default，不报错。
// - 嵌套 Schema：FieldDef{NestedSchema:&addrSchema} 递归校验，
//   错误路径为 "address.city" 而非 "city"。

import (
	"fmt"
	"strconv"
	"strings"

	"schema-validator/models"
)

// ================================================================
// 预实现的辅助函数（候选人应阅读并调用，无需重新实现）
// ================================================================

// CoerceType 尝试类型强转。返回 (coerced_value, error_message)。
// 成功: (converted_value, "")
// 失败: (original_value, error_message)
func CoerceType(value any, expectedType string) (any, string) {
	switch expectedType {
	case "string":
		if _, ok := value.(string); ok {
			return value, ""
		}
		return value, fmt.Sprintf("expected string, got %T", value)
	case "int":
		switch v := value.(type) {
		case int:
			return v, ""
		case int64:
			return int(v), ""
		case float64:
			if v == float64(int(v)) {
				return int(v), ""
			}
			return value, fmt.Sprintf("cannot coerce float64 '%v' to int", v)
		case string:
			parsed, err := strconv.Atoi(v)
			if err != nil {
				return value, fmt.Sprintf("cannot coerce string '%s' to int", v)
			}
			return parsed, ""
		default:
			return value, fmt.Sprintf("expected int, got %T", value)
		}
	case "float":
		switch v := value.(type) {
		case float64:
			return v, ""
		case float32:
			return float64(v), ""
		case int:
			return float64(v), ""
		case string:
			parsed, err := strconv.ParseFloat(v, 64)
			if err != nil {
				return value, fmt.Sprintf("cannot coerce string '%s' to float", v)
			}
			return parsed, ""
		default:
			return value, fmt.Sprintf("expected float, got %T", value)
		}
	case "bool":
		switch v := value.(type) {
		case bool:
			return v, ""
		case string:
			lower := strings.ToLower(v)
			if lower == "true" || lower == "1" {
				return true, ""
			}
			if lower == "false" || lower == "0" {
				return false, ""
			}
			return value, fmt.Sprintf("cannot coerce string '%s' to bool", v)
		default:
			return value, fmt.Sprintf("expected bool, got %T", value)
		}
	default:
		return value, ""
	}
}

// BuildNestedPath 拼接嵌套路径。
// 如 BuildNestedPath("address", "city") → "address.city"
func BuildNestedPath(parent, child string) string {
	if parent == "" {
		return child
	}
	parts := strings.SplitN(parent, ".", 2)
	return parts[0] + "." + child
}

// ================================================================
// F1: Validate — 校验数据 against Schema
// ================================================================

// Validate 校验数据 against Schema。收集所有错误（非短路）。
// TODO: implement
func Validate(schema *models.Schema, data map[string]any) models.ValidationResult {
	return models.ValidationResult{
		IsValid: false,
		Data:    map[string]any{},
		Errors: []models.ValidationError{{
			FieldPath: "_root",
			Rule:      "not_implemented",
			Message:   "Validate() not implemented",
		}},
	}
}
