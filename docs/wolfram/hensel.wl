(* Riemann Proof Atlas: hensel *)

Module[{p = 7, start = 3, steps = 2, a, k, digit, f},
 f[x_] := x^2 - 2;
 a = start;
 Table[
  digit = Mod[-(f[a]/p^k) PowerMod[2 a, -1, p], p];
  a = a + digit p^k;
  {p^(k + 1), digit, a, Mod[f[a], p^(k + 1)]},
  {k, 1, steps}]
]
