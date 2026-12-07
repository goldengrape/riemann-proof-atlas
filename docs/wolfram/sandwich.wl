(* Riemann Proof Atlas: sandwich *)

Module[{n = 9, d = 10, h = 4, err = 2, delta = 1, m = 3, exact, relaxed},
 exact = ((n - d) h + (3 d + n) err + 2 delta)/(n m);
 relaxed = ((3 d + n) err + 2 delta)/(n m);
 {exact, relaxed, relaxed - exact}
]
