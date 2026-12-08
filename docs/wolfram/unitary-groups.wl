(* Riemann Proof Atlas: unitary-groups *)

Module[{jPlus = IdentityMatrix[2], jIndef = DiagonalMatrix[{1, -1}], r, b, th = Pi/5, tVal},
 r = {{Cos[th], -Sin[th]}, {Sin[th], Cos[th]}};
 b[t_] := {{Cosh[t], Sinh[t]}, {Sinh[t], Cosh[t]}};
 tVal = Log[2];
 {{
   Chop[Transpose[r].jPlus.r - jPlus] == {{0, 0}, {0, 0}},
   N[Abs /@ Eigenvalues[r], 6]
  },
  {
   Simplify[Transpose[b[tVal]].jIndef.b[tVal] == jIndef],
   b[tVal],
   Eigenvalues[b[tVal]],
   Det[b[tVal]]
  }}
]
