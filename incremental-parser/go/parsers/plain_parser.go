package parsers

import (
	"fmt"
	"regexp"
	"strings"

	"incremental-parser/models"
)

type PlainParser struct {
	pattern *regexp.Regexp
}

func NewPlainParser() *PlainParser {
	p := &PlainParser{}
	p.pattern = regexp.MustCompile(
		`^\[([^\]]+)\]\s+(\w+)\s+\[([^\]]+)\]\s+(.+)$`,
	)
	return p
}

func (p *PlainParser) FormatName() string {
	return "plain"
}

func (p *PlainParser) CanParse(line string) bool {
	stripped := strings.TrimSpace(line)
	if stripped == "" {
		return false
	}
	return strings.HasPrefix(stripped, "[")
}

func (p *PlainParser) Parse(line string) (*models.ParsedEvent, error) {
	m := p.pattern.FindStringSubmatch(strings.TrimSpace(line))
	if m == nil {
		return nil, fmt.Errorf("PlainParser cannot parse: %q", line)
	}
	return &models.ParsedEvent{
		Timestamp: m[1],
		Level:     strings.ToUpper(m[2]),
		Source:    m[3],
		Message:   m[4],
	}, nil
}