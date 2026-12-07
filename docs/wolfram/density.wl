(* Riemann Proof Atlas: density *)

Module[{scale = 10^4, candidates, badUpper},
 candidates = Floor[scale/10];
 badUpper = Floor[scale^(3/4)/2];
 {candidates, badUpper, Max[0, candidates - badUpper], badUpper < candidates}
]
