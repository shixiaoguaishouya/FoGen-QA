# Run from the repository root. Frozen input files are read only.
# 12-08 audit: paired human vs model comparisons for FoGen-QA section 3.3 (reads paired_long.csv; prints only).
# For each set and model: difference model - human (question means), paired Wilcoxon signed-rank (two-sided,
# normal approximation) at question level and at source-article level (Methods 2.6), Holm across the 4 models
# within each set and test level, and 10,000 paired bootstrap resamples (by question; by source article).
P <- "analysis/inputs/paired_long.csv"
if (!file.exists(P)) stop("Missing frozen comparison table")
d <- read.csv(P, stringsAsFactors = FALSE, encoding = "UTF-8")
# Recreate the original article ordering before the secondary cluster bootstrap.
a <- read.csv("data/metadata/articles.csv", stringsAsFactors = FALSE)
ix <- d$set != "MCQ"
d$article[ix] <- a$source_paper_id[match(d$article[ix], a$article)]
stopifnot(all(nzchar(d$article)), !anyNA(d$article))
set.seed(20261208); B <- 10000
models <- c("gpt", "gemini", "deepseek", "qwen")
sel <- list(MCQ = d$set == "MCQ", GK100 = d$set == "GK100", G400 = d$set == "G400",
            self = d$subgroup == "self", dep = d$subgroup == "dep")
for (s in names(sel)) {
  x <- d[sel[[s]], ]
  h <- x[x$grp == "human", ]; h <- h[order(h$qid), ]
  ai <- split(seq_len(nrow(h)), h$article)
  cat(sprintf("\n===== %s: %d questions, %d source articles; human mean %.4f =====\n",
              s, nrow(h), length(ai), mean(h$score)))
  res <- NULL
  for (m in models) {
    y <- x[x$grp == m, ]; y <- y[match(h$qid, y$qid), ]
    stopifnot(identical(y$qid, h$qid))
    dq <- y$score - h$score
    pq <- suppressWarnings(wilcox.test(y$score, h$score, paired = TRUE, exact = FALSE)$p.value)
    ha <- tapply(h$score, h$article, mean); ya <- tapply(y$score, y$article, mean)[names(ha)]
    pa <- if (length(ha) > 1) suppressWarnings(wilcox.test(ya, ha, paired = TRUE, exact = FALSE)$p.value) else NA
    bq <- replicate(B, mean(sample(dq, replace = TRUE)))
    ba <- replicate(B, mean(dq[unlist(ai[sample(length(ai), length(ai), replace = TRUE)])]))
    res <- rbind(res, data.frame(model = m, model_mean = round(mean(y$score), 4), diff = round(mean(dq), 4),
      ci_question = sprintf("[%+.3f, %+.3f]", quantile(bq, .025), quantile(bq, .975)),
      ci_article = sprintf("[%+.3f, %+.3f]", quantile(ba, .025), quantile(ba, .975)),
      p_question = pq, p_article = pa, stringsAsFactors = FALSE))
  }
  res$holm_question <- p.adjust(res$p_question, "holm")
  res$holm_article <- p.adjust(res$p_article, "holm")
  for (k in c("p_question", "p_article", "holm_question", "holm_article")) res[[k]] <- signif(res[[k]], 3)
  print(res, row.names = FALSE)
}
