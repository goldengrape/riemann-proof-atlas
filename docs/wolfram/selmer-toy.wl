(* Riemann Proof Atlas: selmer-toy *)

Module[{result},
 result = Select[Tuples[Range[0, 4], 3], Mod[{{1, 1, 0}, {0, 1, 1}}.#, 5] == {0, 0} &];
 result
]
