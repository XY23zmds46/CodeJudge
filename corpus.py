"""Fixed, reviewed mutation templates. Never load executable code from model output."""
import random

# Error class, unique anchor, replacement, review hint.
MUTATIONS = {
    "knapsack": [
        ("order", "j=W;j>=w;--j", "j=w;j<=W;++j", "Keep the previous DP layer intact."),
        ("boundary", "j>=w", "j>w", "Check the case where capacity exactly fits."),
        ("objective", "std::max", "std::min", "Check the direction of optimization."),
        ("omission", "i<n", "i<n-1", "Check whether the last item is consumed."),
        ("state", "dp[j-w]+v", "dp[j-w]+w", "Check the value added to the prior state."),
    ],
    "lower_bound": [
        ("boundary", "a[mid]<x", "a[mid]<=x", "Test repeated keys equal to the target."),
        ("omission", "R=n;", "R=n-1;", "The insertion point can be after every key."),
        ("state", "return L;", "return L+1;", "Check the required index base."),
        ("order", "a[mid]<x", "a[mid]>x", "Verify monotonicity against the sort order."),
        ("objective", "return L;", "return std::min(L,1);", "Do not clamp the insertion position."),
    ],
    "lis": [
        ("boundary", "std::lower_bound", "std::upper_bound", "Check equal elements in a strict sequence."),
        ("order", "in>>x;", "in>>x;x=-x;", "Verify direction of monotonicity."),
        ("omission", "i<n", "i<n-1", "Check whether the last element extends a subsequence."),
        ("state", "*pos=x;", "*pos=std::max(*pos,x);", "Maintain the smallest tail for each length."),
        ("objective", "return tail.size();", "return tail.empty()?0:1;", "Return the full optimum, not an existence flag."),
    ],
    "dijkstra": [
        ("order", "edges[u].push_back({v,w})", "edges[v].push_back({u,w})", "Respect edge orientation."),
        ("omission", "i<m", "i<m-1", "Check the final edge."),
        ("state", "d+w<dis[v]", "d+w<dis[v]&&dis[v]==(1ll<<60)", "An already discovered node may improve."),
        ("boundary", "if(u==n)", "if(u==n&&d>0)", "A zero-cost path is valid."),
        ("objective", "if(u==n) return d;", "if(u==n) return d+1;", "Distance is the sum of edge weights."),
    ],
    "fenwick": [
        ("boundary", "i<=n", "i<n", "Check updates at the last index."),
        ("omission", "for(;i;i-=i&-i)", "for(;i>1;i-=i&-i)", "Prefix traversal may visit index one."),
        ("state", "tree[i]+=x", "tree[i]=x", "Updates accumulate."),
        ("order", "tree[i]+=x", "tree[i]-=x", "Check the sign of an update."),
        ("objective", "sum+=tree[i]", "sum=std::max(sum,tree[i])", "Check the aggregate operator."),
    ],
}


def mutate(source, spec):
    _, old, new, _ = spec
    if source.count(old) != 1:
        raise ValueError(f"Stale mutation anchor: {old}")
    return source.replace(old, new)


def generate(task, seed):
    rng = random.Random(seed)
    r = rng.randint
    n = r(8, 18)
    if task == "knapsack":
        return r(2, 16), [(r(1, 12), r(1, 50)) for _ in range(n)]
    if task in ("lis", "lower_bound"):
        values = [r(-5, 5) for _ in range(n)]
        return (None, values) if task == "lis" else (r(-7, 7), sorted(values))
    if task == "fenwick":
        ops = [(1, r(1, n), r(-8, 8)) if r(0, 1) else (2, r(1, n)) for _ in range(20)]
        return n, ops + [(2, n)]
    edges = [(r(1, n), r(1, n), r(0, 9)) for _ in range(2*n)]
    return n, edges + [(1, n, r(0, 9))]


def render(task, arg, rows):
    if task in ("lower_bound", "lis"):
        header = str(len(rows)) + (f" {arg}" if arg is not None else "")
        return header + "\n" + " ".join(map(str, rows)) + "\n"
    header = f"{len(rows)} {arg}" if task == "knapsack" else f"{arg} {len(rows)}"
    return header + "\n" + "".join(" ".join(map(str, row)) + "\n" for row in rows)


def reduce_rows(task, rows, fails):
    """Delete contiguous chunks while maintaining task constraints and output mismatch."""
    parts = 2
    while rows:
        width = (len(rows) + parts - 1) // parts
        for start in range(0, len(rows), width):
            trial = rows[:start] + rows[start+width:]
            if not trial and task != "dijkstra":
                continue
            if task == "fenwick" and not any(row[0] == 2 for row in trial):
                continue
            if fails(trial):
                rows = trial
                parts = max(2, parts - 1)
                break
        else:
            if parts >= len(rows):
                break
            parts = min(len(rows), parts * 2)
    return rows
