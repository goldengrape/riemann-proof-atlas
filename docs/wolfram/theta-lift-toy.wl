(* Riemann Proof Atlas: theta-lift-toy *)

Module[{result},
 result = Module[{k = {{1, 2}, {3, 4}}, f = {1, 0}, g = {1, 1}}, {(k.f).g,
  f.(Transpose[k].g)}];
 result
]
