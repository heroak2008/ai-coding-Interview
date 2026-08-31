package parsers

import "incremental-parser/models"

type Parser interface {
	FormatName() string
	CanParse(line string) bool
	Parse(line string) (*models.ParsedEvent, error)
}