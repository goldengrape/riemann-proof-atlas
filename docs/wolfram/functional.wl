(* Riemann Proof Atlas: functional *)

Module[{s = 3/4 + 2 I, completed, reflection, residual},
 completed[z_] := z (z - 1) Pi^(-z/2) Gamma[z/2] Zeta[z]/2;
 reflection = 1 - s;
 residual = N[completed[s], 45] - N[completed[reflection], 45];
 {reflection, Abs[residual] < 10^-30}
]
