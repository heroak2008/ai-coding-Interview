package validators

import (
	"fmt"
	"regexp"
	"unicode/utf8"

	"schema-validator/models"
)

// MinLen 最小长度校验
func MinLen(n int) models.ValidatorFn {
	return models.ValidatorFn{
		Name: fmt.Sprintf("min_len(%d)", n),
		Fn: func(value any) (bool, string) {
			switch v := value.(type) {
			case string:
				if utf8.RuneCountInString(v) < n {
					return false, fmt.Sprintf("length %d is less than minimum %d", utf8.RuneCountInString(v), n)
				}
			case []any:
				if len(v) < n {
					return false, fmt.Sprintf("length %d is less than minimum %d", len(v), n)
				}
			default:
				return false, "value has no length"
			}
			return true, ""
		},
	}
}

// MaxLen 最大长度校验
func MaxLen(n int) models.ValidatorFn {
	return models.ValidatorFn{
		Name: fmt.Sprintf("max_len(%d)", n),
		Fn: func(value any) (bool, string) {
			switch v := value.(type) {
			case string:
				if utf8.RuneCountInString(v) > n {
					return false, fmt.Sprintf("length %d exceeds maximum %d", utf8.RuneCountInString(v), n)
				}
			case []any:
				if len(v) > n {
					return false, fmt.Sprintf("length %d exceeds maximum %d", len(v), n)
				}
			default:
				return false, "value has no length"
			}
			return true, ""
		},
	}
}

// MinValue 最小值校验
func MinValue(n float64) models.ValidatorFn {
	return models.ValidatorFn{
		Name: fmt.Sprintf("min_value(%v)", n),
		Fn: func(value any) (bool, string) {
			f, ok := toFloat(value)
			if !ok {
				return false, "value is not numeric"
			}
			if f < n {
				return false, fmt.Sprintf("value %v is less than minimum %v", f, n)
			}
			return true, ""
		},
	}
}

// MaxValue 最大值校验
func MaxValue(n float64) models.ValidatorFn {
	return models.ValidatorFn{
		Name: fmt.Sprintf("max_value(%v)", n),
		Fn: func(value any) (bool, string) {
			f, ok := toFloat(value)
			if !ok {
				return false, "value is not numeric"
			}
			if f > n {
				return false, fmt.Sprintf("value %v exceeds maximum %v", f, n)
			}
			return true, ""
		},
	}
}

// Email 邮箱格式校验
var emailPattern = regexp.MustCompile(`^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$`)

func Email() models.ValidatorFn {
	return models.ValidatorFn{
		Name: "email",
		Fn: func(value any) (bool, string) {
			s, ok := value.(string)
			if !ok || !emailPattern.MatchString(s) {
				return false, fmt.Sprintf("'%v' is not a valid email", value)
			}
			return true, ""
		},
	}
}

// Pattern 正则匹配校验
func Pattern(regex string) models.ValidatorFn {
	compiled := regexp.MustCompile(regex)
	return models.ValidatorFn{
		Name: fmt.Sprintf("pattern(%s)", regex),
		Fn: func(value any) (bool, string) {
			s, ok := value.(string)
			if !ok || !compiled.MatchString(s) {
				return false, fmt.Sprintf("'%v' does not match pattern '%s'", value, regex)
			}
			return true, ""
		},
	}
}

// OneOf 枚举值校验
func OneOf(choices ...any) models.ValidatorFn {
	return models.ValidatorFn{
		Name: fmt.Sprintf("one_of(%v)", choices),
		Fn: func(value any) (bool, string) {
			for _, c := range choices {
				if c == value {
					return true, ""
				}
			}
			return false, fmt.Sprintf("'%v' is not one of %v", value, choices)
		},
	}
}

// MinItems 最小元素数校验
func MinItems(n int) models.ValidatorFn {
	return models.ValidatorFn{
		Name: fmt.Sprintf("min_items(%d)", n),
		Fn: func(value any) (bool, string) {
			slice, ok := value.([]any)
			if !ok {
				return false, "value is not a slice"
			}
			if len(slice) < n {
				return false, fmt.Sprintf("items %d is less than minimum %d", len(slice), n)
			}
			return true, ""
		},
	}
}

func toFloat(value any) (float64, bool) {
	switch v := value.(type) {
	case int:
		return float64(v), true
	case int64:
		return float64(v), true
	case float64:
		return v, true
	case float32:
		return float64(v), true
	default:
		return 0, false
	}
}