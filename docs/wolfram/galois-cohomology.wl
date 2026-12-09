(* Riemann Proof Atlas: galois-cohomology *)

Module[{classes, restricted, allowed},
 classes = Tuples[Range[0, 4], 2];
 restricted = Mod[First[#], 5] & /@ classes;
 allowed = Pick[classes, Unitize[restricted], 0];
 {Length[classes], allowed, Length[allowed]}
]
