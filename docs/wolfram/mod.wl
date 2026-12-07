(* Riemann Proof Atlas: mod *)

Module[{target = 1, units = {1, 3}, chi0, chi1, twisted},
 chi0[n_] := Boole[OddQ[n]];
 chi1[n_] := Switch[Mod[n, 4], 1, 1, 3, -1, _, 0];
 twisted[n_] := (chi0[n] chi0[target] + chi1[n] chi1[target])/2;
 <|"Character rows" -> {chi0 /@ units, chi1 /@ units},
   "Sum of nontrivial row" -> Total[chi1 /@ units],
   "Filter at 1,2,3,4" -> Table[twisted[n], {n, 1, 4}]|>
]
