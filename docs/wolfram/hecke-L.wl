(* Riemann Proof Atlas: hecke-L *)

Module[{nMax = 8, ser, tau},
 ser = CoefficientList[Series[q Product[(1 - q^n)^24, {n, 1, nMax}], {q, 0, nMax}], q];
 tau[n_] := ser[[n + 1]];
 {{
   Table[{n, tau[n]}, {n, 1, 6}],
   tau[4] == tau[2]^2 - 2^11,
   tau[6] == tau[2] tau[3]
  },
  Table[{p, Abs[tau[p]], N[2 p^(11/2), 6], N[Abs[tau[p]]/(2 p^(11/2)), 5]}, {p, {2, 3, 5}}]
 }
]
