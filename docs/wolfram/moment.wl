(* Riemann Proof Atlas: moment *)

Module[{t=DiagonalMatrix[{2,1,0}], bound}, bound=Tr[t]^2/Tr[t.t]; {bound, Ceiling[bound], MatrixRank[t]}]
