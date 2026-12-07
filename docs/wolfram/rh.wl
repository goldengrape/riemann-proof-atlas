(* Riemann Proof Atlas: rh *)

Module[{z, source = "ZetaZero"},
 z = Quiet[Check[N[ZetaZero[1], 30], $Failed]];
 If[!NumberQ[z],
  z = N[1/2 + I (141347251417347/10^13), 25];
  source = "rounded candidate"
 ];
 {source, N[z, 15], N[Abs[Zeta[z]], 6]}
]
