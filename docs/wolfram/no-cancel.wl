(* Riemann Proof Atlas: no-cancel *)

Module[{z = 3/4 + I, u = 2/3, beta = 3/5, targetTwist = 0,
  realTwist = 0, s, phi, positiveTest, residue},
 phi = (3 - targetTwist) (1/(s - z) + 1/(s - Conjugate[z]))
       + (2 - realTwist)/(s - u);
 positiveTest = 1/(s - beta) - phi;
 residue[expr_, at_] := SeriesCoefficient[expr, {s, at, -1}];
 {residue[phi, z], residue[phi, u], residue[positiveTest, u]}
]
