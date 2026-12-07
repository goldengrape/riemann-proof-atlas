(* Riemann Proof Atlas: spectral *)

Module[{diagonal = 4, mat, eigen},
 mat = {{diagonal, 1, 0}, {1, 1, 0}, {0, 0, 0}};
 eigen = Eigenvalues[mat];
 <|"Matrix" -> mat, "Eigenvalues" -> eigen,
   "Rank" -> MatrixRank[mat], "Number nonzero" -> Count[eigen, a_ /; a != 0]|>
]
