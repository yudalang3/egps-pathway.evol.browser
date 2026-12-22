src <- readLines("scripts/compare_ggtree_task.R")
prefix <- readLines("scripts/mtv_benchmark/regular.R")
eval(parse(text=prefix[1:(grep('^if\\(stage0',prefix)-1)]))
expr <- src[(grep('^if .*ggtree-geometry',src)[1]+1):(grep('^} else if .*ggtree-reopen',src)[1]-1)]
expr[grep('fixture <-',expr)] <- "    pl <- readRDS(file.path(logdir,paste0('plot-',variant,'.rds'))); fixture <- list(plot=pl, marks=subset(pl$data,label %in% 'CYP46A1' | node %in% groups$node[1])); fixture$marks <- fixture$marks[order(fixture$marks$node),]"
expr[grep('curve <-',expr)] <- "    curve <- to_pixels(layers[[3]]$xend,layers[[3]]$yend)"
eval(parse(text=expr))
