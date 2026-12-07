(* Riemann Proof Atlas: cheby *)

Module[{n = 5, a, pr, known},
 a = Binomial[2 n, n];
 pr = Select[Range[n + 1, 2 n], PrimeQ];
 known = Times @@ pr;
 {pr, a, known, a/known, known <= a <= 4^n}
]
