(* Riemann Proof Atlas: gram *)

Module[{u = {1, 0}, v = {1, 1}, gram, residual},
 If[u.u == 0, "Choose a nonzero vector u.",
  gram = {{u.u, u.v}, {v.u, v.v}};
  residual = v - (v.u)/(u.u) u;
  <|"Gram matrix" -> gram, "Gram determinant" -> Det[gram],
    "Hadamard upper bound" -> (u.u) (v.v),
    "Orthogonal squared lengths product" -> (u.u) (residual.residual)|>
 ]
]
