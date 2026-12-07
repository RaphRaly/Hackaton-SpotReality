;; TRAPPED: grabs up to 1 GiB of Dana's memory (16384 pages of 64 KiB).
;; Expected: refused BEFORE running, because its declared memory maximum is over the limit.
;; (Without a declared maximum it is refused too, and memory.grow past the store limit returns -1.)
(module
  (memory (export "memory") 1 16384)
  (func (export "estimate") (param $len i32) (result i32)
    (drop (memory.grow (i32.const 16383)))
    (i32.const 4200))
)
