(* Riemann Proof Atlas: mobius *)

Module[{n = 12, f, s},
 f[k_] := k;
 s[k_] := Total[f /@ Divisors[k]];
 {Divisors[n], s[n], Total[(MoebiusMu[#] s[n/#]) & /@ Divisors[n]]}
]
