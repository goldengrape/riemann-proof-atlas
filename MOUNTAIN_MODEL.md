# Difficulty terrain model

The mountain is a second view of the existing directed course graph. It does not change course order or prerequisites. It contains 84 lessons: the optional AM–GM analogy is a side branch, and the GRH corollary follows the RH summit.

## Height

For each node `v`, assign a tier floor `b(v)` of 0.06 (F), 0.23 (B1), 0.43 (B2), 0.65 (D), or 0.79 (S). In topological order set

`h(v) = max(b(v), max_{u prerequisite of v}(h(u) + 0.042))`.

Set the RH endpoint to 1. Heights are heuristic course difficulty scores; the tiers and increment are explicit tuning parameters, not measured student outcomes. Tests verify that all 153 prerequisite edges rise strictly and RH is the unique summit.

## Horizontal position

Build token sets from bilingual titles and statements (English words and overlapping Chinese character bigrams). Discard tokens present in over 55% of lessons. Weight each remaining token by `log((N+1)/(df+1))` and take cosine similarity. Connect each node to its three strongest peers above similarity 0.065; their attraction is proportional to similarity. Prerequisite edges exert a stronger attraction, while all node pairs repel one another. A radial force targets radius `0.08 + 0.89(1-h)` around RH. Starting angles are deterministic hashes of node IDs; 240 iterations give a reproducible layout. Neighbors in the graph and in the vocabulary tend to occupy nearby slopes, while earlier lessons spread toward the foothills.

## Surface and reading

At horizontal point `p`, interpolate node heights with positive Shepard weights `w_i = exp(-distance²/0.32) / distance²`, plus a broad low-weight radial hill. The singularity is removable: return the exact node height at a node coordinate. Unlike the previous fixed denominator offset, this agrees continuously with the node heights. Positive weights keep the surface within the range of its inputs and prevent interpolation overshoot. The enlarged terrain fades smoothly to the floor outside the lesson positions.

Draw a denser 95×95 grid with continuous green–gold–terracotta–snow elevation colors. Only edges incident to the selected or hovered node are shown, with arrows pointing from prerequisite to successor. Shared prerequisites can form closed undirected outlines in the full graph; they are not directed cycles. The underlying 153 prerequisite edges remain unchanged and are checked to rise strictly. Canvas uses no third-party script or network request.

The layout is a way to browse a prerequisite graph, not an optimal hiking route or a claim that conceptual distance is known objectively. Readers can still open lessons through the original directory and dependency tree.
