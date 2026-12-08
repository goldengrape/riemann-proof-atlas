(* Riemann Proof Atlas: lattice-covolume *)

Module[{b1 = {{1, 3}, {0, 1}}, bp = {{2, 1}, {0, 3}}, g1, gp, cosets, hermite},
 g1 = Transpose[b1].b1;
 gp = Transpose[bp].bp;
 cosets = Select[Flatten[Table[{x, y}, {x, 0, 3}, {y, 0, 3}], 1],
  Module[{st = LinearSolve[bp, #]}, 0 <= st[[1]] < 1 && 0 <= st[[2]] < 1] &];
 hermite = N[(2/Sqrt[3]) Sqrt[Det[gp]], 6];
 {Det[g1], gp, Det[gp], cosets, Length[cosets], Norm[{2, 0}]^2 <= hermite}
]
