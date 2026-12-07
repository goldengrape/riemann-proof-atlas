(* Riemann Proof Atlas: fta *)

Module[{number = 84, ledger, reconstruction},
 ledger = FactorInteger[number];
 reconstruction = Times @@ (#[[1]]^#[[2]] & /@ ledger);
 <|"Prime-exponent pairs" -> ledger, "Reconstruction" -> reconstruction,
   "Reconstructs exactly" -> (reconstruction === number)|>
]
