# What the intervals cover

Fix n tasks with old and new success probabilities p and q for each task. Each setting gets k independent Bernoulli trials per task. The target H is the finite-task average of h(p,q) = max(p−q,0). Bounds use α = 0.05 and cover one comparison at a time.

## Polynomial envelope

For a task with success counts i,j, return coefficient w[i,j]. Its expectation F(p,q) is the degree-(k,k) Bernstein polynomial with those coefficients. Let c be the largest absolute horizontal or vertical difference between adjacent coefficients. Flipping any single trial changes the mean score by at most c/n. McDiarmid's inequality over 2nk independent trials gives a two-sided radius c sqrt(k log(2/α)/n).

Before using any grades we can choose the coefficient table as a function of n,k alone. On the (m+1)-squared grid, m=48, a linear program constrains F−h between zero and a variable e. It minimizes e plus twice the concentration radius and the two interpolation penalties that depend on c. The constant part of the penalty is omitted from the optimization. The implementation recomputes the achieved extrema and coefficient differences after solving.

For completeness, each pure second derivative of F is bounded by 2k(k−1)c from the Bernstein second-difference formula. Successive linear interpolation in the two axes therefore differs from F by at most t=k(k−1)c/(2m²). Bilinear interpolation of h equals h away from diagonal cells. Within such a cell its excess is nonnegative and at most 1/(4m), by scaling to the unit cell where the interpolant is x(1−y). If the grid residual extrema are a,b, then everywhere a−t ≤ F−h ≤ b+t+1/(4m). Subtract these bias bounds and add the sampling radius to get the interval, then clip to [0,1]. This certificate does not rely on the additional 301×301 numerical check.

## Controls

* Empirical positive part: average max(i/k−j/k,0). Convexity gives upward bias. Using max(z,0)=(z+|z|)/2, Jensen and the variance bound for the difference yields bias at most 1/sqrt(8k). Its bounded-difference radius is sqrt(log(2/α)/(nk)).
* Negative flips: the average of (i/k)(1−j/k) estimates mean p(1−q), an upper bound on H. Signed mean change estimates mean(p−q), a lower bound. Apply the one-sided bounded-difference inequality to each endpoint at α/2. The signed-only control keeps the upper endpoint at 1 because mean change alone supplies no comparably tight upper bound in this implementation.
* Simultaneous per-task binomial intervals: use Clopper–Pearson for each version and task with tail probability α/(4n). Project their Cartesian product to H. This control also requires independent repeats within a task.

## Post hoc testing limit

For an even number of tasks, fix p=1/2 everywhere. Under the null the new agent also has q=1/2 everywhere, so H=0. Pair the tasks; in every pair assign one q=1/2+d and the other q=1/2−d, with independent fair orientations across pairs. Here d=0.040002. Every possible assignment has zero net change and H=d/2=0.020001, above the certification threshold. Assume no additional side observation reveals the orientation. Baseline data have the same law throughout.

Let E denote reporting an upper limit at or below 0.02. Every uniformly valid 95% upper-bound procedure has Pr(E) ≤ 0.05 on every alternative, hence also on their mixture Q. Under the unchanged null P, Pr(E) ≤ 0.05 + TV(P,Q).

For one pair the null count law is the outer product of two Binomial(k,0.5) mass functions. The alternative is the equally weighted mixture of the two products of Binomial(k,0.5±d) in opposite orders. Counts are sufficient: conditional on them, the within-task trial ordering has the same uniform distribution under both laws. Pair laws multiply. If B is their one-pair affinity (sum of square roots of cellwise probability products), the full TV is at most sqrt(1−B^n). A second bound is half the square root of the product chi-square divergence. The one-pair second likelihood moment is ((1+4d²)^(2k)+(1−4d²)^(2k))/2. Raise it to n/2 and subtract one for the product divergence. The code computes both limits and checks the second-moment expression against enumeration. The result applies to these fixed equal allocations and a distribution-free coverage requirement. It leaves room for informative covariates, stronger structural assumptions and alternative allocations.
