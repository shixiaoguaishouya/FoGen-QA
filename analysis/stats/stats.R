# Run from the repository root. Frozen input files are read only.
# 95% CIs by bootstrap (10,000; objective by question, open-ended by source article); pairwise model comparisons
# (paired bootstrap difference + two-sided Wilcoxon signed-rank, Holm within metric x set); sensitivity analyses.
set.seed(20261122); B <- 10000
G <- c("gpt", "gemini", "deepseek", "qwen")
o <- read.csv("analysis/inputs/obj_items.csv"); e <- read.csv("analysis/inputs/oe_items.csv")
q <- function(x) sprintf("%.3f [%.3f, %.3f]", mean(x[[1]]), x[[2]][1], x[[2]][2])
f3 <- function(est, ci) sprintf("%.3f [%.3f, %.3f]", est, ci[1], ci[2])

## objective: per-question score = mean of 3 passes
osc <- sapply(G, function(g) rowMeans(o[, paste0(g, "_r", 1:3)]))
n <- nrow(o); idx <- matrix(sample.int(n, n * B, TRUE), nrow = B)
bootmean <- function(v) { s <- apply(idx, 1, function(i) mean(v[i])); quantile(s, c(.025, .975)) }
cat("# Objective accuracy (3-pass mean), 95% CI bootstrap by question, B =", B, "\n")
for (g in G) cat(sprintf("  %-9s %s\n", g, f3(mean(osc[, g]), bootmean(osc[, g]))))

## open-ended cluster bootstrap by article
cl_boot <- function(d, num, den = NULL) {           # d: rows = questions of one model/set
  arts <- unique(d$article); a <- match(d$article, arts)
  sn <- tapply(d[[num]], a, sum); sd <- if (is.null(den)) tapply(rep(1, nrow(d)), a, sum) else tapply(d[[den]], a, sum)
  est <- sum(sn) / sum(sd)
  k <- length(arts); s <- replicate(B, { i <- sample.int(k, k, TRUE); sum(sn[i]) / sum(sd[i]) })
  c(est, quantile(s, c(.025, .975)))
}
sets <- list(GK100 = quote(set == "GK100"), G400 = quote(set == "G400"),
             self = quote(subgroup == "self"), dep = quote(subgroup == "dep"))
cat("\n# Open-ended metrics, 95% CI cluster bootstrap by source article, B =", B, "\n")
cat("# FCR/fully: final answers; refusal_first/subst_first: first answers (question means); acc_answered: pooled ratio\n")
for (s in names(sets)) for (g in c(G, "qwen_think")) {
  d <- subset(e, model == g & eval(sets[[s]]))
  r <- sapply(c("fcr", "fully", "refusal_first", "subst_first"), function(m) { x <- cl_boot(d, m); sprintf("%.3f [%.3f, %.3f]", x[1], x[2], x[3]) })
  aa <- cl_boot(d, "fully_answered_first_sum", "answered_first_sum")
  cat(sprintf("  %-6s %-10s n=%3d FCR %s | fully %s | 1st-refusal %s | subst-err %s | acc-answered %.3f [%.3f, %.3f]\n",
              s, g, nrow(d), r[1], r[2], r[3], r[4], aa[1], aa[2], aa[3]))
}

## pairwise model comparisons
pairs <- combn(G, 2)
cat("\n# Pairwise comparisons (row model minus column model); paired bootstrap 95% CI; Wilcoxon signed-rank; Holm within metric x set\n")
res <- list()
# objective
P <- c(); out <- c()
for (j in 1:ncol(pairs)) {
  a <- pairs[1, j]; b <- pairs[2, j]; dv <- osc[, a] - osc[, b]
  ci <- bootmean(dv); p <- wilcox.test(osc[, a], osc[, b], paired = TRUE, exact = FALSE)$p.value
  P <- c(P, p); out <- c(out, sprintf("%-9s - %-9s %+.3f [%+.3f, %+.3f]", a, b, mean(dv), ci[1], ci[2]))
}
cat("## objective accuracy (question scores, n =", n, ")\n")
for (j in seq_along(out)) cat(sprintf("  %s  p %.2g  Holm %.2g\n", out[j], P[j], p.adjust(P, "holm")[j]))
for (s in c("GK100", "G400")) {
  P <- c(); out <- c()
  for (j in 1:ncol(pairs)) {
    a <- pairs[1, j]; b <- pairs[2, j]
    da <- subset(e, model == a & set == s); db <- subset(e, model == b & set == s)
    db <- db[match(da$pid, db$pid), ]
    am <- tapply(da$fcr, da$article, mean); bm <- tapply(db$fcr, db$article, mean)  # article means, same order
    p <- wilcox.test(am, bm, paired = TRUE, exact = FALSE)$p.value
    dd <- data.frame(article = da$article, diff = da$fcr - db$fcr)
    x <- cl_boot(dd, "diff")
    P <- c(P, p); out <- c(out, sprintf("%-9s - %-9s %+.3f [%+.3f, %+.3f]", a, b, x[1], x[2], x[3]))
  }
  cat(sprintf("## %s FCR (Wilcoxon on %d article means)\n", s, length(unique(subset(e, set == s & model == "gpt")$article))))
  for (j in seq_along(out)) cat(sprintf("  %s  p %.2g  Holm %.2g\n", out[j], P[j], p.adjust(P, "holm")[j]))
}

## sensitivity analyses
## Preserve the original sequence of bootstrap draws before the reported comparisons.
cat("\n# Sensitivity analyses\n")
s23 <- rowMeans(o[, c("gpt_r2", "gpt_r3")])
invisible(bootmean(s23))
cat("  Median of three passes (objective = majority vote; open-ended = median FCR):\n")
for (g in G) {
  maj <- as.numeric(rowSums(o[, paste0(g, "_r", 1:3)]) >= 2)
  gk <- subset(e, model == g & set == "GK100"); g4 <- subset(e, model == g & set == "G400")
  cat(sprintf("    %-9s objective %.3f (mean %.3f) | GK100 FCR %.3f (mean %.3f) | G400 FCR %.3f (mean %.3f)\n",
              g, mean(maj), mean(osc[, g]), mean(gk$fcr_median), mean(gk$fcr), mean(g4$fcr_median), mean(g4$fcr)))
}
th <- o$qwen_think; dq <- th - osc[, "qwen"]
cat(sprintf("  Qwen thinking-enabled objective (1 pass): %s; difference vs thinking-disabled 3-pass mean %+.3f [%+.3f, %+.3f]\n",
            f3(mean(th), bootmean(th)), mean(dq), bootmean(dq)[1], bootmean(dq)[2]))
for (kt in c("method", "numeric", "conclusion")) { i <- o$ktype == kt
  cat(sprintf("    %-10s think %.3f no-think %.3f diff %+.3f\n", kt, mean(th[i]), mean(osc[i, "qwen"]), mean(dq[i]))) }
for (s in names(sets)) {
  dt <- subset(e, model == "qwen_think" & eval(sets[[s]])); dn <- subset(e, model == "qwen" & eval(sets[[s]]))
  dn <- dn[match(dt$pid, dn$pid), ]
  x <- cl_boot(data.frame(article = dt$article, diff = dt$fcr - dn$fcr), "diff")
  cat(sprintf("  Qwen thinking open-ended %-6s FCR %.3f vs %.3f, diff %+.3f [%+.3f, %+.3f]\n", s, mean(dt$fcr), mean(dn$fcr), x[1], x[2], x[3]))
}

## specialist subsets (models' FIRST answers; humans to be added)
cat("\n# Specialist subsets used for the human comparison (models' first answers)\n")
for (g in G) {
  sp <- o$specialist == 1
  first_obj <- mean(rowMeans(o[sp, paste0(g, "_r", 1:3)]))   # objective follow-up only if no option; first = final in practice
  gk <- subset(e, model == g & set == "GK100"); g5 <- subset(e, model == g & specialist == 1)
  cat(sprintf("  %-9s GK100 FCR(first) %.3f refusal %.3f subst %.3f | G400-50 FCR(first) %.3f refusal %.3f subst %.3f | MCQ-50 acc %.3f\n",
              g, mean(gk$fcr_first), mean(gk$refusal_first), mean(gk$subst_first),
              mean(g5$fcr_first), mean(g5$refusal_first), mean(g5$subst_first), first_obj))
}
