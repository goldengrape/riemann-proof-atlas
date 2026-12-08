(* Riemann Proof Atlas: kronecker-epstein *)

Module[{q = Exp[-2 Pi], etaI, rhsEta, c0Closed, eps = 10^(-6), numLim},
 etaI = q^(1/24) Product[1 - q^n, {n, 1, 20}];
 rhsEta = Gamma[1/4]/(2 Pi^(3/4));
 c0Closed = 2 Pi (EulerGamma + Log[2] + (3/2) Log[Pi] - 2 Log[Gamma[1/4]]);
 numLim = N[4 Zeta[1 + eps] DirichletBeta[1 + eps] - Pi/eps, 10];
 {N[etaI, 12], N[rhsEta, 12], N[c0Closed, 10], numLim, Abs[numLim - c0Closed] < 10^(-4)}
]
