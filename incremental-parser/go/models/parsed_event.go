package models

type ParsedEvent struct {
	Timestamp string            `json:"timestamp"`
	Level     string            `json:"level"`
	Source    string            `json:"source"`
	Message   string            `json:"message"`
	Extras    map[string]any    `json:"extras,omitempty"`
}

func LevelPriority(level string) int {
	order := map[string]int{
		"DEBUG": 0,
		"INFO":  1,
		"WARN":  2,
		"ERROR": 3,
		"FATAL": 4,
	}
	if p, ok := order[level]; ok {
		return p
	}
	return 99
}