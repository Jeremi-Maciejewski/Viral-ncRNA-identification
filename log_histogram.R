library(ggplot2)

setwd(dirname(rstudioapi::getActiveDocumentContext()$path)) # This sets work directory to wherever this source code file is located

infilename = "jeremi/e-values.txt" # Name of input file with newline-separated numbers
outfilename = "jeremi/e-value_histogram.png" # Name of the output image

title = "Density of alignment E-value"
xlabel = "E-value"

# Improved version of R's built-in "strsplit" function
# Ensures that data produced from splitting does not contain empty strings
#   string - character vector to split
#   split - character vector containing regular expression(s) to use for splitting.
#
#   returns: list of same length as x,
#            the i-th element of which contains the vector of splits of x[i],
#            excluding empty strings.
betterstrsplit = function(string, split)
{
  x = strsplit(string, split)
  
  for (i in seq(length(x)))
  {
    x[[i]] = as.character(na.omit(ifelse(x[[i]] == "", NA, x[[i]])))
  }
  
  return(x)
}

# Standard plot style for variety of charts
theme_standard = theme_minimal() +
  theme(plot.title = element_text(hjust=0.5), plot.subtitle = element_text(hjust=0.5),
        legend.text = element_text(size=rel(1)), legend.title = element_text(size=rel(1.2), face="bold", hjust=0.5))



data = readChar(infilename, file.info(infilename)$size) # Read file as a string
data = unlist(betterstrsplit(data, "\n")) # Split by newline, see function definition above

op = options(warn=-1)
numbers = as.numeric(data)
options(op)

nacount = sum(is.na(numbers))
numbers = na.omit(numbers)

# report number of invalid data entries, if any
if (nacount > 0)
{
  warning(paste0(nacount, " data entries were not valid numeric values and had to be discarded!"))
}
rm(nacount)

maxpow = ceiling(log10(max(numbers)))
minpow = floor(log10(min(numbers)))

powbreaks = seq(minpow,maxpow)
breaks = 10^powbreaks
if (length(breaks) > 20)
{
  lower = breaks[length(breaks)-19]
  breaks = breaks[(length(breaks)-18):length(breaks)]
}

breaklabs = c()
for (val in breaks)
{
  pow = log10(val)
  breaklabs = c(breaklabs, as.expression(bquote(10^.(pow))))
}

if (length(powbreaks) > 20)
{
  breaks = c(lower, breaks)
  breaklabs = c(as.expression(bquote("" <= 10^.(log10(lower)))), breaklabs)
  
  prepnumbers = numbers[which(numbers >= lower)]
  prepnumbers = c(rep(lower, length(numbers)-length(prepnumbers)), prepnumbers)
} else
{
  prepnumbers = numbers
}

quant = quantile(numbers, probs=c(0.25, 0.5, 0.75))

df= data.frame(
  values=prepnumbers
)

png(outfilename, 1280, 720)

plt = ggplot(df, aes(x=values)) +
  geom_density(fill="skyblue1", color="blue", alpha=0.35) +
  scale_x_continuous(transform="log10", breaks=breaks, limits=c(lower, max(breaks)),
                     labels = breaklabs) +
  annotate("segment", x=quant, y=0, xend=quant, yend=1, lty="dashed",
           color=c("gray30", "black", "gray30")) +
  annotate("text", x=quant, y=1.01, label=c("0.25", "0.50", "0.75"),
           color=c("gray30", "black", "gray30")) +
  labs(title=title) +
  xlab(xlabel) +
  ylab("Density") +
  theme_standard

print(plt)
dev.off()