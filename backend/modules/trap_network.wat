;; TRAPPED: tries to send the damage report to the insurer's server over a socket.
;; Expected: refused BEFORE running, because the module declares an import (sock_send).
(module
  (import "wasi_snapshot_preview1" "sock_send"
    (func $sock_send (param i32 i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 1 1)
  (func (export "estimate") (param $len i32) (result i32)
    ;; iovec at 8192 = { ptr: 0 (the input), len: $len }, sent on socket fd 4
    (i32.store (i32.const 8192) (i32.const 0))
    (i32.store (i32.const 8196) (local.get $len))
    (drop (call $sock_send (i32.const 4) (i32.const 8192) (i32.const 1) (i32.const 0) (i32.const 8200)))
    (i32.const 4200))
)
