(* Riemann Proof Atlas: density-toy *)

Module[{d = {7, 23, 31}, j = {{5, 1, 1}, {1, 5, 1}}},
 {Total[#^2] & /@ j, Pick[d, Max /@ Transpose[j], _?(# < 4 &)]}]
