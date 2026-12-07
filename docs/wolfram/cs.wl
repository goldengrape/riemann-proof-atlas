(* Riemann Proof Atlas: cs *)

Module[{u = {1, 2}, v = {2, 1}, projection, residual},
 projection = ((u.v)/(v.v)) v;
 residual = u - projection;
 <|"Projection" -> projection, "Residual" -> residual, "Residual dot v" -> residual.v,
   "Squared sides" -> {(u.v)^2, (u.u) (v.v)},
   "Squared lengths" -> {u.u, projection.projection + residual.residual}|>
]
