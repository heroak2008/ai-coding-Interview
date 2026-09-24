package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

var projectDir = candidateProjectDir()
var mainGo = filepath.Join(projectDir, "main.go")

func candidateProjectDir() string {
	if candidateDir := os.Getenv("CANDIDATE_PROJECT_DIR"); candidateDir != "" {
		return candidateDir
	}
	return filepath.Join("..", "..", "go")
}

func runCLI(args []string) (string, string, int, error) {
	allArgs := append([]string{"run", "."}, args...)
	cmd := exec.Command("go", allArgs...)
	cmd.Dir = projectDir
	cmd.Env = append(os.Environ(), "GOMOD="+filepath.Join(projectDir, "go.mod"))
	var stdout, stderr strings.Builder
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	err := cmd.Run()
	exitCode := 0
	if err != nil {
		if exitErr, ok := err.(*exec.ExitError); ok {
			exitCode = exitErr.ExitCode()
		}
	}
	return stdout.String(), stderr.String(), exitCode, nil
}

func createTempFile(t *testing.T, lines []string) string {
	t.Helper()
	tmpDir := t.TempDir()
	path := filepath.Join(tmpDir, "events.log")
	content := strings.Join(lines, "\n") + "\n"
	if err := os.WriteFile(path, []byte(content), 0644); err != nil {
		t.Fatal(err)
	}
	return path
}

var samplePlainLines = []string{
	"[2024-01-15T10:30:00] INFO [app] Application started",
	"[2024-01-15T10:30:01] WARN [db] Connection timeout",
	"[2024-01-15T10:30:02] ERROR [auth] Login failed for user admin",
	"[2024-01-15T10:30:03] INFO [app] Request processed",
	"[2024-01-15T10:30:04] DEBUG [cache] Cache miss for key user:123",
}

var sampleJSONLines = []string{
	`{"ts":"2024-01-15T10:30:00","level":"INFO","src":"app","msg":"Application started"}`,
	`{"ts":"2024-01-15T10:30:01","level":"WARN","src":"db","msg":"Connection timeout","retry":3}`,
	`{"ts":"2024-01-15T10:30:02","level":"ERROR","src":"auth","msg":"Login failed for user admin"}`,
}

var sampleKVLines = []string{
	`ts=2024-01-15T10:30:00 level=INFO src=app msg="Application started"`,
	`ts=2024-01-15T10:30:01 level=WARN src=db msg="Connection timeout" retry=3`,
	`ts=2024-01-15T10:30:02 level=ERROR src=auth msg="Login failed for user admin"`,
}

func TestParsePlain(t *testing.T) {
	path := createTempFile(t, samplePlainLines)
	stdout, _, code, _ := runCLI([]string{"parse", path})
	if code != 0 {
		t.Fatalf("parse plain should return 0, got %d", code)
	}
	if !strings.Contains(stdout, "INFO") {
		t.Error("should contain INFO level")
	}
	if !strings.Contains(stdout, "ERROR") {
		t.Error("should contain ERROR level")
	}
}

func TestParseJSON(t *testing.T) {
	path := createTempFile(t, sampleJSONLines)
	stdout, _, code, _ := runCLI([]string{"parse", path})
	if code != 0 {
		t.Fatalf("parse JSON should return 0, got %d", code)
	}
	if !strings.Contains(stdout, "INFO") {
		t.Error("should contain INFO level")
	}
	if !strings.Contains(stdout, "ERROR") {
		t.Error("should contain ERROR level")
	}
}

func TestParseMixed(t *testing.T) {
	mixed := append(append([]string{}, samplePlainLines[:2]...), sampleJSONLines[1])
	mixed = append(mixed, sampleKVLines[2])
	mixed = append(mixed, samplePlainLines[3])
	path := createTempFile(t, mixed)
	stdout, _, code, _ := runCLI([]string{"parse", path})
	if code != 0 {
		t.Fatalf("parse mixed should return 0, got %d", code)
	}
	if !strings.Contains(stdout, "INFO") {
		t.Error("should contain INFO level")
	}
	if !strings.Contains(stdout, "ERROR") {
		t.Error("should contain ERROR level")
	}
}

func TestStats(t *testing.T) {
	path := createTempFile(t, samplePlainLines)
	stdout, _, code, _ := runCLI([]string{"stats", path})
	if code != 0 {
		t.Fatalf("stats should return 0, got %d", code)
	}
	if !strings.Contains(strings.ToLower(stdout), "plain") && !strings.Contains(stdout, "5") {
		t.Error("stats should contain format distribution info")
	}
}