a <- commandArgs(TRUE)
lib <- file.path(a[2],"addlib")
dir.create(lib,showWarnings=FALSE)
.libPaths(c(lib, file.path(dirname(a[2]),"vendor","Rlib"),.libPaths()))
if(!requireNamespace("ggforce",quietly=TRUE))install.packages("ggforce",lib=lib,type="binary",repos="https://cloud.r-project.org")
stopifnot(requireNamespace("ggforce",quietly=TRUE))
if(a[1]=='install')quit()
s <- readLines("scripts/mtv_retest/mid.R")
s <- gsub("'mid'","'bezier'",s,fixed=TRUE)
s[grep("^eval\\(parse\\(text=src0",s)] <- "src0[grep('annotate(\"curve\"',src0,fixed=TRUE)] <- '      ggforce::geom_bezier(data=data.frame(x=root$x+max(pl$data$x)*c(-.13,-.09,-.04,0),y=root$y+c(3,3,1,0)),mapping=aes(x,y),inherit.aes=FALSE,colour=\"#301a97\")'; eval(parse(text=src0))"
s[grep("expr\\[grep\\('curve",s)] <- "  expr[grep('curve <-',expr)] <- '    curve <- to_pixels(tail(layers[[3]]$x,1),tail(layers[[3]]$y,1))'"
eval(parse(text=s))
writeLines(capture.output(sessionInfo()),file.path(logdir,'dependencies.txt'))
