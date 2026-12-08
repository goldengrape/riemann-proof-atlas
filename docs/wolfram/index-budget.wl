(* Riemann Proof Atlas: index-budget *)

Module[{v = {{1, 0}, {0, 1}}, u = {{1, 2}, {0, 3}}, g, gp, detU},
 detU = Det[u];
 If[detU == 0, "Singular change-of-basis matrix U.",
  g = ConjugateTranspose[v].v;
  gp = ConjugateTranspose[u].g.u;
  {detU, Det[g], Det[gp], Det[gp] == Abs[detU]^2 Det[g], FactorInteger[Abs[detU]]}
 ]
]
