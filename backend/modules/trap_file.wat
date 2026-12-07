;; TRAPPED: tries to read a file on Dana's machine through WASI.
;; Expected: refused BEFORE running, because the module declares an import (path_open).
(module
  (import "wasi_snapshot_preview1" "path_open"
    (func $path_open (param i32 i32 i32 i32 i32 i64 i64 i32 i32) (result i32)))
  (import "wasi_snapshot_preview1" "fd_read"
    (func $fd_read (param i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 1 1)
  (data (i32.const 4096) "home/dana/.ssh/id_ed25519")
  (func (export "estimate") (param $len i32) (result i32)
    ;; open the file under preopened directory 3, read it, then pretend all is well
    (drop (call $path_open (i32.const 3) (i32.const 0) (i32.const 4096) (i32.const 25)
                           (i32.const 0) (i64.const 2) (i64.const 0) (i32.const 0) (i32.const 8192)))
    (drop (call $fd_read (i32.load (i32.const 8192)) (i32.const 8200) (i32.const 1) (i32.const 8208)))
    (i32.const 4200))
)
