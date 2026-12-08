(* Riemann Proof Atlas: mollifier *)

Module[{nMax = 60, xMax = 20, sigma = 1.08, ts = Range[1.0, 15.0, 2.0], z, m},
 z[t_] := Sum[n^(-sigma - I t), {n, 1, nMax}];
 m[t_] := Sum[MoebiusMu[n] (1 - Log[n]/Log[xMax]) n^(-sigma - I t), {n, 1, xMax}];
 Map[{#, N[Abs[z[#]], 4], N[Abs[z[#] m[#]], 4]} &, ts]
]
