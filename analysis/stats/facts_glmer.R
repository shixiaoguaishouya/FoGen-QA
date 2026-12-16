# Run from the repository root. Frozen input files are read only.
# (Methods v5, 2.5.3: fixed effects = model + knowledge type + specificity + exposure + consequence + year;
#  random intercepts = source article / question / fact).
# Primary model: G400 required facts (828 facts x 4 models x 3 passes = 9,936 rows), first answers.
#   GK100 is excluded from the primary model because all its facts are general knowledge with no numerical
#   facts and a single exposure level, so spec and expo would be perfectly collinear with the set.
# Robustness check: all 969 required facts (G400 + GK100), spec/expo replaced by the set indicator.
# Reference levels as in glmer_objective_v2.R: model gpt, ktype method, spec single_paper_specific,
#   expo body, cons background_knowledge, year 2005-2009.
suppressMessages(library(lme4))
d <- read.csv("analysis/inputs/facts_long.csv", stringsAsFactors = FALSE)
# Recover the original random-effect ordering from public article identifiers.
articles <- read.csv("data/metadata/articles.csv", stringsAsFactors = FALSE)
d$article <- articles$source_paper_id[match(d$article, articles$article)]
stopifnot(!anyNA(d$article), all(nzchar(d$article)))

d$model <- relevel(factor(d$model), ref = "gpt")
d$ktype <- relevel(factor(d$ktype), ref = "method")
d$spec  <- relevel(factor(d$spec),  ref = "single_paper_specific")
d$expo  <- relevel(factor(d$expo),  ref = "body")
d$cons  <- relevel(factor(d$cons),  ref = "background_knowledge")
d$year  <- relevel(factor(d$year),  ref = "2005–2009")

show <- function(m, d, tag) {
  cf <- summary(m)$coefficients
  ci <- confint(m, parm = "beta_", method = "Wald")
  out <- data.frame(term = rownames(cf), OR = exp(cf[, 1]), lo = exp(ci[rownames(cf), 1]),
                    hi = exp(ci[rownames(cf), 2]), p = cf[, 4])
  cat(sprintf("\n===== %s: rows %d, questions %d, facts %d, articles %d =====\n",
              tag, nrow(d), length(unique(d$qid)), length(unique(d$fact_id)), length(unique(d$article))))
  print(format(out, digits = 3), row.names = FALSE)
  vc <- VarCorr(m)
  cat("random intercept SD:",
      paste(sprintf("%s %.3f", names(vc), sapply(vc, function(v) sqrt(v[1]))), collapse = " | "), "\n")
  cat("convergence messages:", paste(m@optinfo$conv$lme4$messages, collapse = "; "), "\n")
}

# ---------------- primary: G400 ----------------
d4 <- subset(d, set == "G400")
cat("correct rate (first answers, G400):", round(mean(d4$correct), 3), "\n")
cat("facts per question:", round(mean(table(d4$qid)) / 12, 3), "(every fact seen 4 models x 3 runs)\n")
t0 <- Sys.time()
m <- glmer(correct ~ model + ktype + numeric + spec + expo + cons + year +
             (1 | article) + (1 | qid) + (1 | fact_id),
           data = d4, family = binomial,
           control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
cat("fit seconds", round(as.numeric(difftime(Sys.time(), t0, units = "secs"))), "\n")
show(m, d4, "primary, G400")
cat("\nLRT per attribute (drop one term at a time):\n")
for (term in c("ktype", "numeric", "spec", "expo", "cons", "year", "model")) {
  m0 <- update(m, as.formula(paste(". ~ . -", term)))
  a <- anova(m0, m)
  cat(sprintf("  drop %-7s chi2 %.1f df %d p %.2g\n", term, a$Chisq[2], a$Df[2], a$`Pr(>Chisq)`[2]))
}

# ---------------- robustness: all open-ended facts, set as the specific/general axis ----------------
d$set <- factor(d$set, levels = c("G400", "GK100"))
m2 <- glmer(correct ~ model + ktype + numeric + cons + year + set +
              (1 | article) + (1 | qid) + (1 | fact_id),
            data = d, family = binomial,
            control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
show(m2, d, "robustness, G400 + GK100")
