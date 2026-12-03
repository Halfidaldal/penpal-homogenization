# Loaders for data/processed. In a notebook: source(here::here("R/data.R"))
suppressMessages({library(arrow); library(dplyr)})

proc <- function(...) here::here("data", "processed", ...)

# A processed table, e.g. read_data("stories"), read_data("xstory_pairs_natural")
read_data <- function(name, ...) as.data.frame(read_parquet(proc(paste0(name, ".parquet")), ...))

# An embedding matrix with one row per unit and the unit key as row names.
#   read_emb("qzhou_story", story_id %in% ids)        rows named by story_id
#   read_emb("qzhou_window", window_id %in% ids)      rows named by window_id
#   read_emb("qzhou_contrib", story_id %in% ids)      rows named story_id|contribution
# Filters are applied before the data are loaded, so subsets of the large tables stay cheap.
read_emb <- function(name, ...) {
  d <- open_dataset(proc("embeddings", paste0(name, ".parquet")))
  if (...length()) d <- filter(d, ...)
  d <- as.data.frame(collect(d))
  e <- grepl("^e[0-9]{4}$", names(d))
  keys <- d[!e]
  m <- as.matrix(d[e])
  rownames(m) <- if ("contribution" %in% names(keys)) paste(keys$story_id, keys$contribution, sep = "|") else keys[[1]]
  m
}
