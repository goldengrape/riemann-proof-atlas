(* Riemann Proof Atlas: local-global-euler *)

Module[{u = {{6, 1}, {0, 5}}, g = {{2, 1}, {1, 3}}, detU, gp, sPrimes, ledger, euler, tau, s = 7},
 detU = Det[u];
 If[!MatrixQ[u, IntegerQ] || detU == 0, "Use a nonsingular integer matrix U.",
  gp = Transpose[u].g.u;
  sPrimes = First /@ Select[FactorInteger[Abs[detU]], First[#] > 1 &];
  ledger = Table[{p, IntegerExponent[Abs[detU], p],
   2 IntegerExponent[Abs[detU], p] Log[p]}, {p, DeleteDuplicates[Join[sPrimes, {7}]]}];
  tau = <|2 -> -24, 3 -> 252, 5 -> 4830, 7 -> -16744|>;
  euler[ps_] := Product[1/(1 - tau[p] p^(-s) + p^(11 - 2 s)), {p, ps}];
  {
   sPrimes,
   ledger,
   Simplify[Log[Det[gp]/Det[g]] == Total[ledger[[All, 3]]]],
   N[{euler[{2, 3, 5, 7}], euler[Complement[{2, 3, 5, 7}, sPrimes]], euler[{7}]}, 8]
  }
 ]
]
