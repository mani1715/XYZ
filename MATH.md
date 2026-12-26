# Review II · Equations and their interpretation

|Module|What to explain|
|---|---|
|M0|Estimate generalization with the mean of K validation scores, Σ sₖ / K. Keep training and validation files disjoint and reserve evaluation files. The training–validation gap helps diagnose overfitting.|
|M1|Imbalance ratio = max class count / min class count. Pearson r = cov(X,Y)/(σX σY). Spearman correlation applies Pearson to ranks. Flag values outside Q1 − 1.5 IQR and Q3 + 1.5 IQR.|
|M2|Standardize with (x − μ)/σ or use (x − median)/IQR. SMOTE adds x + λ(neighbor − x), 0 ≤ λ ≤ 1. Mutual information is the expected log ratio of joint density to the product of marginal densities.|
|M3|Linear logits z = Wx + b give softmax pᵢ = exp(zᵢ)/Σ exp(zⱼ). Trees reduce impurity using Gini 1 − Σp² or entropy −Σp log p. A canonical binary SVM margin spans 2/‖w‖.|
|M4|Boosting minimizes Σ loss(y,F(x)) + Σ Ω(tree). An average of B equally variable learners with pairwise correlation ρ has variance σ²[ρ + (1−ρ)/B]. Voting uses Σwᵢpᵢ/Σwᵢ. The stack learns softmax(Wz + b) from nine out-of-fold margins.|
|M5|TPE models densities of promising and other trials and prioritizes high density ratios. Temperature scaling uses softmax(z/T). Multiclass Brier = mean over rows of Σ(pₖ − 1[y=k])². In a reliability bin compare average probability with observed frequency.|
|M6|F1 = 2TP/(2TP+FP+FN). Macro averages give classes equal weight. Weighted averages use class frequency. Balanced accuracy is macro recall. OvR AUC averages the probability a positive ranks above a negative with half credit for ties.|
|M6|For confusion matrix total s, trace c, predicted totals p and actual totals t, MCC = (cs − p·t)/√[(s² − p·p)(s² − t·t)]. McNemar's large-sample statistic is (b−c)²/(b+c) for discordant counts. Here the exact test conditions on b+c using Binomial(b+c, 0.5).|
|M7|SHAP sums marginal changes f(S ∪ {i}) − f(S) over subsets excluding i, weighted by size(S)! × (n−size(S)−1)! / n!. Base + Σφ equals the raw margin. The linear stack also adds the meta intercept.|
|M8|Index = 50p(Suspect) + 100p(Pathological). Low below 25, Intermediate from 25 to below 75, High from 75. Confidence is max p. These weights, bands and review cutoffs are illustrative.|
|M9|Each monthly bar is the sum of current retained save events by UTC month and band. Edits add events. Deleting a case removes its events. Counts do not estimate incidence.|
|M10|SUS = 2.5 × [Σ odd (xᵢ−1) + Σ even (5−xᵢ)]. Use sample SD with denominator n−1 for n ≥ 2.|

