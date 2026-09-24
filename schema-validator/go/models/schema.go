package models

// ValidationError 表示单个校验错误
type ValidationError struct {
	FieldPath string `json:"field_path"`
	Rule      string `json:"rule"`
	Message   string `json:"message"`
}

// ValidationResult 表示校验结果
type ValidationResult struct {
	IsValid bool              `json:"is_valid"`
	Data    map[string]any    `json:"data"`
	Errors  []ValidationError `json:"errors"`
}

// ValidatorFn 校验函数类型
// 返回 (true, "") 表示通过，(false, message) 表示失败
type ValidatorFn struct {
	Fn   func(value any) (bool, string)
	Name string
}

// FieldDef 字段定义
type FieldDef struct {
	ExpectedType  string         // "string", "int", "float", "bool", "slice", "map"
	Validators    []ValidatorFn
	Optional      bool
	Default       any
	NestedSchema  *Schema
}

// Schema 数据校验 Schema（不可变定义）
type Schema struct {
	Name   string
	Fields map[string]FieldDef
}

// NewSchema 创建 Schema
func NewSchema(fields map[string]FieldDef, name string) *Schema {
	return &Schema{Name: name, Fields: fields}
}
