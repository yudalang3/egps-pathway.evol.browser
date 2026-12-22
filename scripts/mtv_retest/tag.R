# Same ggtree construction. Anchor the review label to the plot, independent of the tree.
src0 <- readLines('scripts/mtv_retest/regular.R')
src0 <- gsub("'regular'","'tag'",src0,fixed=TRUE)
src0[grep('pl <- pl \\+ annotate',src0)] <- '    pl <- pl + labs(tag="CYP57 review") + theme(plot.margin=margin(0,0,0,0),plot.tag.position=c(.12,.96),plot.tag=element_text(hjust=0,vjust=0,colour="#102938",family="Arial")) +'
eval(parse(text=src0))
if(stage0=='regular'){
  # Use device positions of the actual tag glyphs from SVG during validation.
  src <- readLines("scripts/compare_ggtree_task.R")
  expr <- src[(grep('^if .*ggtree-geometry',src)[1]+1):(grep('^} else if .*ggtree-reopen',src)[1]-1)]
  expr[grep('fixture <-',expr)] <- "    pl <- readRDS(file.path(logdir,paste0('plot-',variant,'.rds'))); fixture <- list(plot=pl, marks=subset(pl$data,label %in% 'CYP46A1' | node %in% groups$node[1])); fixture$marks <- fixture$marks[order(fixture$marks$node),]"
  expr[grep('curve <-',expr)] <- "    curve <- to_pixels(layers[[3]]$xend,layers[[3]]$yend)"
  expr[grep('text <- to_pixels',expr)] <- "    text <- cbind(x=.12*dims[1], y=.04*dims[2])"
  eval(parse(text=expr))
}
