(* Riemann Proof Atlas: cauchy *)

Module[{power = 1, t, circle, integrand, integral},
 circle = Exp[I t];
 integrand = FullSimplify[D[circle, t]/circle^power];
 integral = FullSimplify[Integrate[integrand, {t, 0, 2 Pi}]];
 <|"Parametrized integrand" -> integrand, "Contour integral" -> integral,
   "Divided by 2 Pi I" -> FullSimplify[integral/(2 Pi I)]|>
]
