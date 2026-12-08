(* Riemann Proof Atlas: automorphic-forms *)

Module[{reduceStep, z0 = 1/4 + I/2, orbit},
 reduceStep[z_] := Module[{w = z - Round[Re[z]]},
  If[Abs[w] < 1, -1/w, w]];
 If[Im[z0] <= 0, "Require z0 in the upper half-plane Im[z0] > 0.",
  orbit = NestWhileList[reduceStep, z0, !(Abs[Re[#]] <= 1/2 && Abs[#] >= 1) &, 1, 20];
  {orbit, {Abs[Re[Last[orbit]]] <= 1/2, Abs[Last[orbit]] >= 1}, Im /@ orbit}
 ]
]
