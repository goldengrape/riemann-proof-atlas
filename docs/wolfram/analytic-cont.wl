(* Riemann Proof Atlas: analytic-cont *)

Module[{zIn = -4/10, zOut = -3/2, kMax = 50, f1, f2In, f2Out},
 If[Abs[zIn] >= 1 || Abs[zOut + 1] >= 2, "Choose zIn in |z|<1 and zOut in |z+1|<2.",
  f1 = Sum[zIn^k, {k, 0, kMax}];
  f2In = (1/2) Sum[((zIn + 1)/2)^k, {k, 0, kMax}];
  f2Out = (1/2) Sum[((zOut + 1)/2)^k, {k, 0, kMax}];
  {N[f1, 10], N[f2In, 10], N[f2Out, 10], N[1/(1 - zOut), 10]}
 ]
]
