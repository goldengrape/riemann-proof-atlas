(* Riemann Proof Atlas: cm *)

Module[{orders = {5, 9}, p = 3, c, z, k, j, poly, derivative, v, orderMax},
 orderMax = Max[Append[orders, 2]];
 c = ConstantArray[0, orderMax + 1];
 c[[2]] = 1;
 Do[
  poly = Sum[c[[j + 1]] z^j, {j, 0, k + 1}];
  c[[k + 3]] = -2 Coefficient[Expand[poly^3], z, k]/((k + 1) (k + 2)),
  {k, 0, orderMax - 2}];
 Table[
  derivative = k! c[[k + 1]];
  v = If[derivative == 0, Infinity, IntegerExponent[Abs[derivative], p]];
  {k, derivative, v, Floor[k p/(p^2 - 1)]}, {k, orders}]
]
