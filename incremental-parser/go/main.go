package main

import (
	"fmt"
	"os"

	"incremental-parser/commands"
)

func main() {
	if len(os.Args) < 2 {
		printUsage()
		os.Exit(0)
	}

	subcmd := os.Args[1]
	args := os.Args[2:]

	switch subcmd {
	case "parse":
		commands.CmdParse(args)
	case "stats":
		commands.CmdStats(args)
	default:
		fmt.Fprintf(os.Stderr, "未知命令: %s\n", subcmd)
		printUsage()
		os.Exit(1)
	}
}

func printUsage() {
	fmt.Println("incremental-parser — 增量协议解析命令行工具")
	fmt.Println()
	fmt.Println("用法:")
	fmt.Println("  incremental-parser parse <logfile>")
	fmt.Println("  incremental-parser stats <logfile>")
}