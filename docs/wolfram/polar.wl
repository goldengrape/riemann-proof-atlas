(* Riemann Proof Atlas: polar *)

Module[{radius = 1, r, disk, all},
 disk = Integrate[2 Pi r Exp[-Pi r^2], {r, 0, radius}];
 all = Integrate[2 Pi r Exp[-Pi r^2], {r, 0, Infinity}];
 <|"Disk" -> disk, "Whole plane" -> all,
   "Omitted (exact)" -> FullSimplify[all - disk], "Omitted (numeric)" -> N[all - disk]|>
]
