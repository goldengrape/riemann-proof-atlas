(* Riemann Proof Atlas: fta *)

Module[{number = 84, ledger, reconstruction},
 If[!IntegerQ[number] || number <= 1, "Use an integer greater than 1.",
  ledger = FactorInteger[number];
  reconstruction = Times @@ (#[[1]]^#[[2]] & /@ ledger);
  <|"Prime-exponent pairs" -> ledger, "Reconstruction" -> reconstruction,
    "Reconstructs exactly" -> (reconstruction === number)|>
 ]
]
