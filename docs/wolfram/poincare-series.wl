(* Riemann Proof Atlas: poincare-series *)

Module[{k = 12, m = 1, n = 1, areaF, xInt, yInt},
 areaF = Integrate[1/y^2, {x, -1/2, 1/2}, {y, Sqrt[1 - x^2], Infinity}];
 xInt = Integrate[Exp[2 Pi I (m - n) x], {x, 0, 1}];
 yInt = Assuming[k >= 4 && m > 0, Integrate[Exp[-4 Pi m y] y^(k - 2), {y, 0, Infinity}]];
 {areaF, xInt, yInt, yInt == (k - 2)!/(4 Pi m)^(k - 1)}
]
