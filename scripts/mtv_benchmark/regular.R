# Share the fixed inputs and checked T1 layers without reusing custom mark geometry.
args0 <- commandArgs(TRUE)
stage0 <- args0[1]
read_prefix <- function(f, stop_at) {
  lines <- readLines(f, warn=FALSE)
  eval(parse(text=lines[seq_len(grep(stop_at, lines, fixed=TRUE)[1]-1L)]),.GlobalEnv)
}
read_prefix("scripts/compare_tool_tasks.R",'if (stage == "prepare")')
read_prefix("scripts/compare_ggtree_task.R",'add_ggtree_marks <- function')
dir.create(file.path(logdir,'regular'),showWarnings=FALSE)
logdir <- file.path(logdir,'regular')
if(stage0=="regular"){
  writeLines(sort(getNamespaceExports('ggtree')),file.path(logdir,'ggtree-api.txt'))
  bird <- ape::read.tree(bird_path)
  # Explicit companion workflow using ape, separate from ggtree.
  a <- ape::drop.tip(bird,'Ciconiiformes')
  a$edge.length[a$edge[,2]==match('Tinamiformes',a$tip.label)] <- 20.8
  ape::write.tree(a,file=file.path(logdir,'ape.nwk'),digits=17)
  render_ggtree(ggtree(a)+geom_tiplab(),'gg-bird',canvases$base)
  for (v in names(canvases)){
    pl <- build_ggtree(v)
    leaf <- subset(pl$data,label=="CYP46A1")
    root <- subset(pl$data,node==groups$node[1])
    stopifnot(nrow(leaf)==1,nrow(root)==1)
    pl <- pl + annotate("text",x=.12*max(pl$data$x),y=min(pl$data$y)-1,label="CYP57 review",hjust=0,family="Arial") +
      annotate("segment",x=leaf$x-.15*max(pl$data$x),y=leaf$y+2,xend=leaf$x,yend=leaf$y,
        arrow=grid::arrow(length=grid::unit(2,"mm"),type="closed")) +
      annotate("curve",x=root$x-.13*max(pl$data$x),y=root$y+3,xend=root$x,yend=root$y,curvature=.4)
    saveRDS(pl,file.path(logdir,paste0('plot-',v,'.rds')))
    if(v=='base')saveRDS(pl,file.path(logdir,'gg.rds'))
    tryCatch(render_ggtree(pl,paste0('gg-',v),canvases[[v]]),error=function(e)message(v,conditionMessage(e)))
  }
} else {
  pl <- readRDS(file.path(logdir,'gg.rds'))
  render_ggtree(pl,stage0,canvases$base)
}
