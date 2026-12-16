# Run from the repository root. Frozen input files are read only.
# 12-08 audit item 8: random-effects sensitivity for the fact-level models (reads facts_long.csv only; writes nothing)
suppressMessages(library(lme4))
src <- "analysis/inputs/facts_long.csv"
raw <- read.csv(src, stringsAsFactors = FALSE)
# Recover the original random-effect ordering from public article identifiers.
articles <- read.csv("data/metadata/articles.csv", stringsAsFactors = FALSE)
raw$article <- articles$source_paper_id[match(raw$article, articles$article)]
stopifnot(!anyNA(raw$article), all(nzchar(raw$article)))

prep <- function(x) {
  x$model <- relevel(factor(x$model), ref = "gpt")
  x$ktype <- relevel(factor(x$ktype), ref = "method")
  x$cons  <- relevel(factor(x$cons),  ref = "background_knowledge")
  x$year  <- relevel(factor(x$year),  ref = "2005–2009")
  x$numeric <- factor(x$numeric, levels = c("non_numeric", "numeric"))
  x
}
ctl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
show <- function(m, tag) {
  cf <- summary(m)$coefficients
  ci <- confint(m, parm = "beta_", method = "Wald")
  cat(sprintf("\n===== %s =====\n", tag))
  cat("isSingular:", isSingular(m), "| logLik", round(as.numeric(logLik(m)), 2), "| AIC", round(AIC(m), 1), "\n")
  vc <- VarCorr(m)
  cat("random intercept SD:", paste(sprintf("%s %.4f", names(vc), sapply(vc, function(v) sqrt(v[1]))), collapse = " | "), "\n")
  cat("convergence:", paste(m@optinfo$conv$lme4$messages, collapse = "; "), "\n")
  k <- rownames(cf) != "(Intercept)"
  out <- data.frame(term = rownames(cf)[k], OR = round(exp(cf[k, 1]), 4),
                    lo = round(exp(ci[rownames(cf)[k], 1]), 4), hi = round(exp(ci[rownames(cf)[k], 2]), 4),
                    p = signif(cf[k, 4], 3))
  print(out, row.names = FALSE)
}
# combined G400 + GK100, as the second model in facts_glmer.R
d <- prep(raw); d$set <- factor(d$set, levels = c("G400", "GK100"))
cat("combined rows", nrow(d), "questions", length(unique(d$qid)), "facts", length(unique(d$fact_id)), "articles", length(unique(d$article)), "\n")
fx <- "correct ~ model + ktype + numeric + cons + year + set"
mA <- glmer(as.formula(paste(fx, "+ (1 | article) + (1 | qid) + (1 | fact_id)")), data = d, family = binomial, control = ctl)
show(mA, "combined: article + question + fact (as reported)")
mB <- glmer(as.formula(paste(fx, "+ (1 | qid) + (1 | fact_id)")), data = d, family = binomial, control = ctl)
show(mB, "combined: question + fact (article intercept dropped)")
cat("\nLRT for the article intercept (combined):\n"); print(anova(mB, mA))
mC <- glmer(as.formula(paste(fx, "+ (1 | fact_id)")), data = d, family = binomial, control = ctl)
show(mC, "combined: fact only")
# G400 primary model, for comparison
d4 <- prep(subset(raw, set == "G400"))
d4$spec <- relevel(factor(d4$spec), ref = "single_paper_specific")
d4$expo <- relevel(factor(d4$expo), ref = "body")
fx4 <- "correct ~ model + ktype + numeric + spec + expo + cons + year"
m4 <- glmer(as.formula(paste(fx4, "+ (1 | article) + (1 | qid) + (1 | fact_id)")), data = d4, family = binomial, control = ctl)
show(m4, "G400: article + question + fact (as reported)")
m4b <- glmer(as.formula(paste(fx4, "+ (1 | qid) + (1 | fact_id)")), data = d4, family = binomial, control = ctl)
show(m4b, "G400: question + fact (article intercept dropped)")
cat("\nLRT for the article intercept (G400):\n"); print(anova(m4b, m4))
