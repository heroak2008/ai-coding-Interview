package main

import (
	"fmt"
	"os"

	"schema-validator/engine"
	"schema-validator/models"
	"schema-validator/validators"
)

func main() {
	if len(os.Args) < 2 {
		printUsage()
		os.Exit(0)
	}

	subcmd := os.Args[1]

	switch subcmd {
	case "demo":
		runDemo()
	case "help":
		printUsage()
	default:
		fmt.Fprintf(os.Stderr, "未知命令: %s\n", subcmd)
		printUsage()
		os.Exit(1)
	}
}

func printUsage() {
	fmt.Println("schema-validator — 声明式数据校验 SDK")
	fmt.Println()
	fmt.Println("用法:")
	fmt.Println("  schema-validator demo    运行演示")
	fmt.Println("  schema-validator help    显示帮助")
}

func runDemo() {
	schema := models.NewSchema(map[string]models.FieldDef{
		"name":  {ExpectedType: "string", Validators: []models.ValidatorFn{validators.MinLen(1), validators.MaxLen(100)}},
		"age":   {ExpectedType: "int", Validators: []models.ValidatorFn{validators.MinValue(0), validators.MaxValue(150)}},
		"email": {ExpectedType: "string", Validators: []models.ValidatorFn{validators.Email()}},
		"tags":  {ExpectedType: "slice", Validators: []models.ValidatorFn{validators.MinItems(1)}, Optional: true},
	}, "UserSchema")

	fmt.Printf("Schema: %s\n", schema.Name)
	fmt.Printf("Fields: %v\n", mapKeys(schema.Fields))
	fmt.Println()

	result1 := engine.Validate(schema, map[string]any{
		"name": "Alice", "age": 25, "email": "alice@example.com",
	})
	fmt.Printf("Valid:   is_valid=%v data=%v\n", result1.IsValid, result1.Data)

	result2 := engine.Validate(schema, map[string]any{
		"name": "", "age": -1, "email": "invalid",
	})
	fmt.Printf("Invalid: is_valid=%v errors=%d\n", result2.IsValid, len(result2.Errors))
	for _, err := range result2.Errors {
		fmt.Printf("  - %s: [%s] %s\n", err.FieldPath, err.Rule, err.Message)
	}
}

func mapKeys(m map[string]models.FieldDef) []string {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	return keys
}