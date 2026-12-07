(* Riemann Proof Atlas: pringsheim *)

Module[{ratio = 2, z, sign, series},
 Table[
  series = 1/(1 - sign ratio z);
  {First@SolveValues[Denominator[series] == 0, z], 1/ratio,
   CoefficientList[Normal@Series[series, {z, 0, 4}], z]},
  {sign, {1, -1}}]
]
