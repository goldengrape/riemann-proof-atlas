(* Riemann Proof Atlas: product *)

Module[{a=12/5, factors, local}, factors=Join[FactorInteger[Numerator[a]], ({#[[1]],-#[[2]]}& /@ FactorInteger[Denominator[a]])]; local=(#[[1]]^(-#[[2]])& /@ factors); {factors, local, Abs[a] (Times @@ local)}]
