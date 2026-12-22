# Same selectors on two leaf orders, seven layouts and both sides of the curve.
args <- commandArgs(TRUE)
.libPaths(c(normalizePath(args[1]),.libPaths()))
library(yytree)
run <- function() {
  config_yytree(args[2])
  on.exit(quit_yytree())
  for (order in 1:2) for (code in 1:7) {
    tree <- c("((A:1,B:2):1,(C:1,D:2):2);","((D:2,C:1):2,(B:2,A:1):1);")[order]
    p <- yytree(tree, width = 1000, height = 800) + yytree::layout(code=code) +
      free_line(0,0,1,1,start_anchor="D",end_anchor=c("B","A")) +
      free_arrow(5,10,30,25,mode="percent",end_anchor="A",head_style="filled") +
      free_bezier(matrix(c(10,90,150,200,340,130,99,88),4,byrow=TRUE),mode="pixel",
                  start_anchor=c("A","B"),end_anchor="D")
    prefix <- file.path(args[3],paste0("order",order,"-layout",code))
    saveRDS(p,paste0(prefix,".rds"))
    export(plot=readRDS(paste0(prefix,".rds")),file=paste0(prefix,".svg"))
    cat("Exported",prefix,"\n")
  }
}
run()
