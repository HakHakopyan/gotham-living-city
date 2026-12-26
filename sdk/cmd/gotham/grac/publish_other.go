//go:build !android || !arm64

package grac

import "os"

func publishFileOnce(src, dst string) error { return os.Link(src, dst) }
