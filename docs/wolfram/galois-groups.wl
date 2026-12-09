(* Riemann Proof Atlas: galois-groups *)

Module[{primes, split, stabilizer},
 primes = {2, 3, 5, 7, 13};
 split = If[# == 2, "ramified", If[Mod[#, 4] == 1, "split", "inert"]] & /@ primes;
 stabilizer = If[# == "split", 1, 2] & /@ split;
 Transpose[{primes, split, stabilizer}]
]
