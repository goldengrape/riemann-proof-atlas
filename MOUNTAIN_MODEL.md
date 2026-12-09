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

Place community centers using inter-community affinity and repulsion. Relax course nodes with the same affinity and repulsion forces, projecting each step back onto the course's difficulty contour. This lets the forces organize location around the summit while the radius follows difficulty exactly.

Node colors distinguish communities; terrain colors encode difficulty independently. Community buttons open their representative lessons. The route network includes cross-community prerequisites.

## Surface and reading

Use the radial profile `h(r) = max(0, 1 − (r/R)²)²` with `R = 1.22`. The profile rises strictly from the foot to RH and has zero slope at both. A course of height `h` belongs at radius `R sqrt(1 − sqrt(h))`. Equal heights share a contour. This replaces the previous weighted average of nearby course heights, which could form hollows next to the summit.

Routes interpolate radius inward and take the shorter angular turn between their endpoints. They are then subdivided and projected onto the 96×96 display mesh, with arrows from prerequisite to successor. The analytical path climbs throughout. The display mesh approximates it with flat triangles and can introduce small local height differences.

The layout is a way to browse a prerequisite graph, not an optimal hiking route or a claim that conceptual distance is known objectively. Readers can still open lessons through the original directory and dependency tree.
