(* Riemann Proof Atlas: local-global-euler *)

Module[{a = 180/49, fac, infNorm, localNorms, prodVal, logSum},
 If[!NumericQ[a] || a == 0, "Choose nonzero rational a.",
  fac = FactorInteger[Abs[a]];
  infNorm = Abs[a];
  localNorms = (#[[1]]^(-#[[2]])) & /@ fac;
  prodVal = infNorm Times @@ localNorms;
  logSum = N[Log[infNorm] + Total[Log /@ localNorms], 12];
  {fac, infNorm, localNorms, prodVal, Chop[logSum]}
 ]
]
