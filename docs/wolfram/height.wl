(* Riemann Proof Atlas: height *)

Module[{v = {{1, 1}, {0, 2}}, u = DiagonalMatrix[{3, 1}], g, gp},
 g = ConjugateTranspose[v].v;
 gp = ConjugateTranspose[u].g.u;
 {Det[g], Det[gp], Sqrt[Det[gp]/Det[g]]}
]
