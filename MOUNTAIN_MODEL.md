# Difficulty terrain model

The mountain is a second view of the existing directed course graph. It does not change course order or prerequisites. It contains 84 lessons: the optional AM–GM analogy is a side branch, and the GRH corollary follows the RH summit.

## Height

For each node `v`, assign a tier floor `b(v)` of 0.06 (F), 0.23 (B1), 0.43 (B2), 0.65 (D), or 0.79 (S). In topological order set

`h(v) = max(b(v), max_{u prerequisite of v}(h(u) + 0.042))`.

Set the RH endpoint to 1. Heights are heuristic course difficulty scores; the tiers and increment are explicit tuning parameters, not measured student outcomes. Tests verify that all 153 prerequisite edges rise strictly and RH is the unique summit.

## Horizontal position and natural communities

Build token sets from bilingual titles and statements (English words and overlapping Chinese character bigrams). Discard tokens present in over 55% of lessons. Weight remaining terms by `log((N+1)/(df+1))`, then use cosine similarity. Keep each node's three strongest peers above 0.065.

Construct an undirected affinity graph with weight 0.7 for a direct prerequisite, twice the cosine similarity for semantic neighbors, and 0.6 times the Jaccard similarity of prerequisite sets. This graph is used for layout only; it never changes directed prerequisites.

Starting with individual nodes, greedily merge communities while the weighted modularity gain is positive. No number of communities or discipline labels is prescribed. On the current course data this produces seven groups, modularity approximately 0.488. A representative course (maximum internal weighted degree) names each group; these labels are navigation aids, not asserted discipline classifications.

Place community centers using attraction proportional to inter-community affinity and pairwise repulsion. Within communities, nodes attract along affinity edges, repel one another, and are weakly drawn to their community center. More advanced nodes receive a weak pull toward the summit, while low nodes avoid a small summit neighborhood; there is no fixed target ring for every difficulty. Larger height differences increase preferred horizontal separation. RH is fixed at the origin. Deterministic starting coordinates and iteration order make the result reproducible.

Node colors distinguish communities; terrain colors encode difficulty independently. Community buttons open their representative lessons. The route network includes cross-community prerequisites.

## Surface and reading

At horizontal point `p`, interpolate node heights with positive Shepard weights `w_i = exp(-distance²/0.32) / distance²`, plus a broad low-weight radial hill. The singularity is removable: return the exact node height at a node coordinate. Unlike the previous fixed denominator offset, this agrees continuously with the node heights. Positive weights keep the surface within the range of its inputs and prevent interpolation overshoot. The enlarged terrain fades smoothly to the floor outside the lesson positions.

Draw a 96×96 grid with continuous elevation colors. Project each directed prerequisite edge vertically onto the rendered mesh and split it at triangle boundaries. Draw each segment with its triangle so foreground terrain can cover distant routes. All 153 edges appear as thin lines with arrows from prerequisite to successor. Edges incident to the active lesson are highlighted. A route may cross a valley between its endpoints. The strict height increase applies to the lesson endpoints.

The layout is a way to browse a prerequisite graph, not an optimal hiking route or a claim that conceptual distance is known objectively. Readers can still open lessons through the original directory and dependency tree.
