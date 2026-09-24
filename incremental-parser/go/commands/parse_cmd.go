package commands

import (
	"fmt"
	"os"
	"strings"

	"incremental-parser/parsers"
)

var plainParser = parsers.NewPlainParser()

func CmdParse(args []string) {
	// TODO: implement
	fmt.Println("TODO: implement parse command")
}

func CmdStats(args []string) {
	// TODO: implement
	fmt.Println("TODO: implement stats command")
}

func loadFile(filepath string) ([]string, error) {
	data, err := os.ReadFile(filepath)
	if err != nil {
		return nil, fmt.Errorf("file not found: %s", filepath)
	}
	lines := strings.Split(string(data), "\n")
	return lines, nil
}