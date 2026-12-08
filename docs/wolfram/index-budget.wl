(* Riemann Proof Atlas: index-budget *)

Module[{v = {{1, 0}, {0, 1}}, u = {{1, 2}, {0, 3}}, g, gp, detU},
 If[!MatrixQ[u, IntegerQ] || Det[u] == 0, "Use a nonsingular integer matrix U.",
  detU = Det[u];
  g = ConjugateTranspose[v].v;
  gp = ConjugateTranspose[u].g.u;
  {detU, Det[g], Det[gp], Det[gp] == Abs[detU]^2 Det[g],
   Select[FactorInteger[Abs[detU]], First[#] > 1 &]}
 ]
]
