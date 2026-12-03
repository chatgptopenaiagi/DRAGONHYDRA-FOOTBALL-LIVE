package guardian

import "golang.org/x/sys/windows"

func splitArgs(s string) ([]string, error) { return windows.DecomposeCommandLine(s) }
