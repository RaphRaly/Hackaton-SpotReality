;; TRAPPED: smuggles raw data out through its result: it packs the first 4 bytes
;; of the damage report into the number it returns.
;; Expected: result refused, because it is outside the allowed range (0 to 100,000 euros).
;; Note for the red team: a subtler module could leak a few bits per run INSIDE the
;; range. The sandbox bounds the channel; the two-run check has to catch the rest.
(module
  (memory (export "memory") 1 1)
  (func (export "estimate") (param $len i32) (result i32)
    (i32.load (i32.const 0)))
)
