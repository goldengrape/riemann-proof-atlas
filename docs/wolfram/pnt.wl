(* Riemann Proof Atlas: pnt *)

Module[{cutoff = 10, modulus = 4, residue, integers, rows},
 rows = Table[
   integers = Select[Range[2, cutoff], Mod[#, modulus] == residue && MangoldtLambda[#] > 0 &];
   {residue, integers, Times @@ (First@First@FactorInteger[#] & /@ integers)},
   {residue, Select[Range[1, modulus], CoprimeQ[#, modulus] &]}];
 {rows, cutoff/EulerPhi[modulus]}
]
