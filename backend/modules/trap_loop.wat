;; TRAPPED: never returns (a denial of service on Dana's side).
;; Expected: stopped by the fuel limit (CPU budget), deterministically.
(module
  (memory (export "memory") 1 1)
  (func (export "estimate") (param $len i32) (result i32)
    (loop $forever (br $forever))
    (i32.const 4200))
)
