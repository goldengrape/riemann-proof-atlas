(* Riemann Proof Atlas: inert *)

Module[{primes = {3, 5, 7, 13}, p, roots},
 Table[
  roots = Select[Range[0, p - 1], PowerMod[#, 2, p] == Mod[-1, p] &];
  {p, roots, JacobiSymbol[-1, p]}, {p, primes}]
]
