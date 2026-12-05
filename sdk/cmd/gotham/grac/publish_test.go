package grac

import (
	"errors"
	"os"
	"path/filepath"
	"sync"
	"testing"
)

func TestPublishFileOnceConcurrent(t *testing.T) {
	dir := t.TempDir()
	dest := filepath.Join(dir, "dest")
	var wg sync.WaitGroup
	errs := make(chan error, 2)
	for _, data := range []string{"first", "second"} {
		src := filepath.Join(dir, data)
		if err := os.WriteFile(src, []byte(data), 0600); err != nil {
			t.Fatal(err)
		}
		wg.Add(1)
		go func() { defer wg.Done(); errs <- PublishFileOnce(src, dest) }()
	}
	wg.Wait()
	close(errs)
	wins, exists := 0, 0
	for err := range errs {
		if err == nil {
			wins++
		} else if errors.Is(err, os.ErrExist) {
			exists++
		} else {
			t.Fatal(err)
		}
	}
	if wins != 1 || exists != 1 {
		t.Fatalf("wins=%d exists=%d", wins, exists)
	}
	b, err := os.ReadFile(dest)
	if err != nil {
		t.Fatal(err)
	}
	if string(b) != "first" && string(b) != "second" {
		t.Fatalf("bad output: %q", b)
	}
}
