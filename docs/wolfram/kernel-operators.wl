(* Riemann Proof Atlas: kernel-operators *)

Module[{k = {{2, 1}, {0, 1}}, gram, entrySq, trK, sVals, nGrid = 8, gMat},
 gram = Transpose[k].k;
 entrySq = Total[Flatten[Abs[k]^2]];
 trK = Tr[gram];
 sVals = SingularValueList[N[k, 12]];
 gMat = Table[N[Exp[-((i - j)/nGrid)^2]], {i, 1, nGrid}, {j, 1, nGrid}];
 {{
   entrySq, trK, Total[sVals^2], Chop[Total[sVals^2] - entrySq]
  },
  {
   N[Total[Flatten[gMat^2]], 8],
   N[Tr[Transpose[gMat].gMat], 8],
   N[Total[Eigenvalues[gMat]^2], 8]
  }}
]
