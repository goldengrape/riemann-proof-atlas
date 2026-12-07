(* Riemann Proof Atlas: poisson *)

Module[{shift = 1/3, scale = 2, cutoff = 10, direct, fourier},
 direct = Total[Table[Exp[-Pi scale (shift + n)^2], {n, -cutoff, cutoff}]];
 fourier = Total[Table[Exp[-Pi k^2/scale] Cos[2 Pi k shift]/Sqrt[scale],
    {k, -cutoff, cutoff}]];
 <|"Gaussian lattice sum" -> N[direct, 12], "Fourier sum" -> N[fourier, 12],
   "Absolute difference" -> Abs[N[direct, 16] - N[fourier, 16]]|>
]
