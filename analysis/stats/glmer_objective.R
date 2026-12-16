# Run from the repository root. Frozen input files are read only.
# correct ~ model + knowledge type + specificity + exposure + consequence + year + (1 | question)
suppressMessages(library(lme4))
d <- read.csv("analysis/inputs/objective_long.csv", stringsAsFactors = FALSE)
d <- subset(d, spec != "error" & cons != "error")
d$model <- relevel(factor(d$model), ref = "gpt")
d$ktype <- relevel(factor(d$ktype), ref = "method")
d$spec  <- relevel(factor(d$spec),  ref = "single_paper_specific")
d$expo  <- relevel(factor(d$expo),  ref = "body")
d$cons  <- relevel(factor(d$cons),  ref = "background_knowledge")
d$year  <- relevel(factor(d$year),  ref = "2005–2009")
cat("rows", nrow(d), "questions", length(unique(d$qid)), "\n")
t0 <- Sys.time()
m <- glmer(correct ~ model + ktype + spec + expo + cons + year + (1 | qid), data = d, family = binomial,
           control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
cat("fit seconds", round(as.numeric(difftime(Sys.time(), t0, units = "secs"))), "\n")
cf <- summary(m)$coefficients
ci <- confint(m, parm = "beta_", method = "Wald")
out <- data.frame(term = rownames(cf), OR = exp(cf[, 1]), lo = exp(ci[rownames(cf), 1]), hi = exp(ci[rownames(cf), 2]),
                  p = cf[, 4])
print(format(out, digits = 3), row.names = FALSE)
cat("\nrandom intercept SD (question):", round(sqrt(VarCorr(m)$qid[1]), 3), "\n")
cat("convergence messages:", paste(m@optinfo$conv$lme4$messages, collapse = "; "), "\n")
# type-II style likelihood-ratio tests per attribute
for (term in c("ktype", "spec", "expo", "cons", "year", "model")) {
  m0 <- update(m, as.formula(paste(". ~ . -", term)))
  a <- anova(m0, m)
  cat(sprintf("LRT drop %-6s chi2 %.1f df %d p %.2g\n", term, a$Chisq[2], a$Df[2], a$`Pr(>Chisq)`[2]))
}
