(* Riemann Proof Atlas: geo *)

Module[{r = 1/2, limit, partial},
 limit = 1/(1 - r);
 Grid[Prepend[Table[
   partial = Total[Table[r^k, {k, 0, n}]];
   {n, partial, limit - partial, r^(n + 1)/(1 - r)},
   {n, 0, 4}], {"N", "partial sum", "gap", "formula for gap"}], Frame -> All]
]
