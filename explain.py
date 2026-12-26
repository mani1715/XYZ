import numpy as np
from lime.lime_tabular import LimeTabularExplainer

def explain(stack,reference,reference_classes,v,c):
    # Local probability surrogate. Inputs can be correlated, so expose fit quality.
    surrogate=LimeTabularExplainer(reference,feature_names=stack.features,random_state=42,
        mode='classification',discretize_continuous=True,feature_selection='none')
    local=surrogate.explain_instance(np.array(v,dtype=float),stack.predict_proba,
        labels=(c,),num_features=len(v),num_samples=1500)
    lime=[dict(index=int(i),rule=rule,weight=float(w)) for (i,_),(rule,w) in
          zip(local.local_exp[c],local.as_list(label=c))]
    # Nearest different prediction among observed development vectors only.
    scale=reference.std(0)
    distance=np.linalg.norm((reference-v)/np.where(scale>0,scale,1),axis=1)
    distance[reference_classes==c]=np.inf
    j=distance.argmin()
    return dict(featureNames=stack.features,lime=lime,fidelity=float(local.score),contrast=reference[j].tolist(),
                contrastClass=int(reference_classes[j]))

def waterfall(r,names):
    ranked=sorted(zip(names,r['effects']),key=lambda x:-abs(x[1]))
    terms=ranked[:7]+[('Other 14 features',sum(v for _,v in ranked[7:]))]
    start=r['base']
    steps=[]
    for name,value in terms:
        steps.append(dict(name=name,start=start,end=start+value))
        start+=value
    return steps



# Index effects are a separate output from TreeSHAP on the winning raw margin.
# The width and both endpoints describe one range. Moving them together keeps
# the identity width = maximum - minimum intact at every step of a permutation.
INDEX_GROUPS = (
    ("Baseline heart rate", (0,), " bpm"),
    ("Heart rate accelerations", (1,), "/s"),
    ("Fetal movements", (2,), "/s"),
    ("Uterine contractions", (3,), "/s"),
    ("Light heart rate drops", (4,), "/s"),
    ("Severe heart rate drops", (5,), "/s"),
    ("Prolonged heart rate drops", (6,), "/s"),
    ("Time with abnormal short-term variability", (7,), "%"),
    ("Mean short-term variability", (8,), ""),
    ("Time with abnormal long-term variability", (9,), "%"),
    ("Mean long-term variability", (10,), ""),
    ("Histogram range", (11, 12, 13), ""),
    ("Histogram peaks", (14,), ""),
    ("Empty histogram bins", (15,), ""),
    ("Histogram mode", (16,), ""),
    ("Histogram mean", (17,), ""),
    ("Histogram median", (18,), ""),
    ("Histogram variance", (19,), ""),
    ("Histogram tendency", (20,), ""),
)


def permutation_shap(values, reference, score):
    """Grouped interventional SHAP for a scalar model, with paired random orders.

    Each development row starts one random path and its reverse. A feature's
    contribution is its average marginal change across these paths. Every path
    telescopes from a real reference score to the score for the submitted row.
    Only the individual allocations are Monte Carlo estimates.
    """
    n, width = reference.shape
    count = len(INDEX_GROUPS)
    membership = np.empty(width, dtype=int)
    for i, (_, indices, _) in enumerate(INDEX_GROUPS):
        membership[list(indices)] = i

    # A local generator makes UI and PDF agree without sharing random state.
    ranks = np.random.default_rng(42).random((n, count)).argsort(axis=1)
    steps = np.arange(1, count)[None, :, None]
    base = np.asarray(score(reference))
    target = score(np.asarray(values, dtype=float)[None, :])[0]
    effects = np.zeros(count)
    for positions in (ranks, count - 1 - ranks):
        selected = positions[:, None, membership] < steps
        mixed = np.where(selected, values, reference[:, None, :])
        intermediate = score(mixed.reshape(-1, width)).reshape(n, count - 1)
        delta = np.diff(intermediate, axis=1, prepend=base[:, None], append=target)
        effects += np.take_along_axis(delta, positions, axis=1).mean(axis=0) / 2
    return float(base.mean()), effects


def index_explanation(values, reference, score):
    base, effects = permutation_shap(values, reference, score)
    medians = np.median(reference, axis=0)
    factors = []
    for (name, indices, unit), points in zip(INDEX_GROUPS, effects):
        i = indices[0]
        if len(indices) > 1:
            display = f"{values[12]:g} to {values[13]:g} (width {values[11]:g})"
            # Medians of the endpoints need not differ by the median width.
            typical = f"width {medians[11]:g}"
        else:
            display = f"{values[i]:.4g}{unit}"
            typical = f"{medians[i]:.4g}{unit}"
        factors.append(dict(name=name, indices=list(indices), value=display,
                            typical=typical, points=float(points)))
    factors.sort(key=lambda item: -abs(item["points"]))
    # Keep the two largest changes and include the strongest opposing
    # contribution when it is large enough to display to one decimal place.
    highlights = [0, 1, 2]
    if factors[0]["points"] * factors[1]["points"] > 0:
        for i, factor in enumerate(factors[2:], start=2):
            if factor["points"] * factors[0]["points"] < 0 and abs(factor["points"]) >= 0.05:
                highlights[2] = i
                break
    return dict(base=base, referenceCount=len(reference), factors=factors, highlights=highlights)

