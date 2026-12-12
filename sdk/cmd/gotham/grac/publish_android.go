//go:build android && arm64

package grac

import (
	"os"
	"syscall"
	"unsafe"
)

func publishFileOnce(src, dst string) error {
	old, err := syscall.BytePtrFromString(src)
	if err != nil {
		return err
	}
	newPath, err := syscall.BytePtrFromString(dst)
	if err != nil {
		return err
	}
	// AT_FDCWD is -100, represented as an unsigned syscall argument.
	const atFDCWD = ^uintptr(99)
	const renameNoReplace = 1
	_, _, errno := syscall.Syscall6(syscall.SYS_RENAMEAT2, atFDCWD, uintptr(unsafe.Pointer(old)), atFDCWD, uintptr(unsafe.Pointer(newPath)), renameNoReplace, 0)
	if errno != 0 {
		return &os.LinkError{Op: "renameat2", Old: src, New: dst, Err: errno}
	}
	return nil
}
