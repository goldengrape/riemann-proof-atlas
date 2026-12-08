(* Riemann Proof Atlas: zero-free *)

Module[{angles = Range[0, 2 Pi, Pi/3], poly, x = 10^12, eps = 1/2, c1 = 1/10, x1},
 poly = Table[{th, Simplify[3 + 4 Cos[th] + Cos[2 th]], Simplify[2 (1 + Cos[th])^2]}, {th, angles}];
 x1 = Exp[N[x^(eps/6)]];
 {poly, {x1Log -> Log[x1], pntDecay -> Exp[-c1 Sqrt[Log[x1]]], targetPower -> N[x^(-1/2), 6]}}
]
