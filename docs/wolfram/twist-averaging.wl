(* Riemann Proof Atlas: twist-averaging *)

Module[{result},
 result = Module[{values = {1, 1, 5}, threshold = 4}, {Total[values^2],
  Floor[Total[values^2]/threshold^2]}];
 result
]
