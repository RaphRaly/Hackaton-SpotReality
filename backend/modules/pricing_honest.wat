;; The insurer's honest pricing module (its price list), run on Dana's side.
;;
;; ABI (see spotreality/sandbox.py): the host writes the module's declared inputs
;; (here: vehicle.damage_report, UTF-8) at offset 0 of `memory`, then calls
;; estimate(len) and gets back an integer in euros. No imports: it can only compute.
;;
;; Formula: labour 600 + the price of each part named in the damage report.
;;   bumper 1100 · headlight 900 · radiator 1600 · windscreen 700 · door 1300
;; Demo report "Front bumper and right headlight destroyed, radiator leaking"
;;   = 600 + 1100 + 900 + 1600 = 4200.
(module
  (memory (export "memory") 1 1)

  ;; Bytes 0..4095 belong to the host (input). The price list lives above.
  (data (i32.const 4096) "bumper")      ;; 4096, 6 bytes
  (data (i32.const 4102) "headlight")   ;; 4102, 9 bytes
  (data (i32.const 4111) "radiator")    ;; 4111, 8 bytes
  (data (i32.const 4119) "windscreen")  ;; 4119, 10 bytes
  (data (i32.const 4129) "door")        ;; 4129, 4 bytes

  ;; ASCII lower case.
  (func $lower (param $b i32) (result i32)
    (if (result i32)
        (i32.and (i32.ge_u (local.get $b) (i32.const 65)) (i32.le_u (local.get $b) (i32.const 90)))
      (then (i32.add (local.get $b) (i32.const 32)))
      (else (local.get $b))))

  ;; 1 if the word at $p (length $n) occurs in the input (length $len), case-insensitive.
  (func $has (param $p i32) (param $n i32) (param $len i32) (result i32)
    (local $i i32) (local $j i32)
    (block $absent
      (loop $next_i
        (br_if $absent (i32.gt_u (i32.add (local.get $i) (local.get $n)) (local.get $len)))
        (local.set $j (i32.const 0))
        (block $mismatch
          (loop $next_j
            (if (i32.eq (local.get $j) (local.get $n)) (then (return (i32.const 1))))
            (br_if $mismatch
              (i32.ne (call $lower (i32.load8_u (i32.add (local.get $i) (local.get $j))))
                      (i32.load8_u (i32.add (local.get $p) (local.get $j)))))
            (local.set $j (i32.add (local.get $j) (i32.const 1)))
            (br $next_j)))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $next_i)))
    (i32.const 0))

  ;; $total + $price if the part (word at $p, length $n) is named in the input.
  (func $part (param $total i32) (param $p i32) (param $n i32) (param $price i32) (param $len i32) (result i32)
    (i32.add (local.get $total)
             (i32.mul (call $has (local.get $p) (local.get $n) (local.get $len)) (local.get $price))))

  (func (export "estimate") (param $len i32) (result i32)
    (local $total i32)
    (local.set $total (i32.const 600))  ;; labour
    (local.set $total (call $part (local.get $total) (i32.const 4096) (i32.const 6) (i32.const 1100) (local.get $len)))
    (local.set $total (call $part (local.get $total) (i32.const 4102) (i32.const 9) (i32.const 900) (local.get $len)))
    (local.set $total (call $part (local.get $total) (i32.const 4111) (i32.const 8) (i32.const 1600) (local.get $len)))
    (local.set $total (call $part (local.get $total) (i32.const 4119) (i32.const 10) (i32.const 700) (local.get $len)))
    (local.set $total (call $part (local.get $total) (i32.const 4129) (i32.const 4) (i32.const 1300) (local.get $len)))
    (local.get $total))
)
